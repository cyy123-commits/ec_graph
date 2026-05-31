
from langchain_core.output_parsers import JsonOutputParser, StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_deepseek import ChatDeepSeek
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_neo4j import Neo4jGraph, Neo4jVector
from neo4j_graphrag.types import SearchType

from configuration.config import *


class ChatService:
    def __init__(self):
        self.graph=Neo4jGraph(
            url=NEO4J_CONFIG["uri"],
            username=NEO4J_CONFIG["auth"][0],
            password=NEO4J_CONFIG["auth"][1],
        )
        #定义嵌入模型
        self.embedding_model=HuggingFaceEmbeddings(
            model_name="BAAI/bge-large-zh-v1.5",
            encode_kwargs={"normalize_embeddings": True}
        )

        #定义大语言模型
        self.llm=ChatDeepSeek(
            model='deepseek-v4-flash',

            api_key=API_KEY

        )

        #定义所有实体对应的混合检索neo4jvector
        self.neo4j_vectors={
            "Trademark":Neo4jVector.from_existing_index(
                self.embedding_model,
                url=NEO4J_CONFIG["uri"],
                username=NEO4J_CONFIG["auth"][0],
                password=NEO4J_CONFIG["auth"][1],
                index_name="trademark_vector_index",
                keyword_index_name="trademark_fulltext_index",
                search_type=SearchType.HYBRID
            ),
            "SPU": Neo4jVector.from_existing_index(
                self.embedding_model,
                url=NEO4J_CONFIG["uri"],
                username=NEO4J_CONFIG["auth"][0],
                password=NEO4J_CONFIG["auth"][1],
                index_name="spu_vector_index",
                keyword_index_name="spu_fulltext_index",
                search_type=SearchType.HYBRID
            ),
            "SKU": Neo4jVector.from_existing_index(
                self.embedding_model,
                url=NEO4J_CONFIG["uri"],
                username=NEO4J_CONFIG["auth"][0],
                password=NEO4J_CONFIG["auth"][1],
                index_name="sku_vector_index",
                keyword_index_name="sku_fulltext_index",
                search_type=SearchType.HYBRID
            ),
            "Category1": Neo4jVector.from_existing_index(
                self.embedding_model,
                url=NEO4J_CONFIG["uri"],
                username=NEO4J_CONFIG["auth"][0],
                password=NEO4J_CONFIG["auth"][1],
                index_name="category1_vector_index",
                keyword_index_name="category1_fulltext_index",
                search_type=SearchType.HYBRID

            ),
            "Category2": Neo4jVector.from_existing_index(
                self.embedding_model,
                url=NEO4J_CONFIG["uri"],
                username=NEO4J_CONFIG["auth"][0],
                password=NEO4J_CONFIG["auth"][1],
                index_name="category2_vector_index",
                keyword_index_name="category2_fulltext_index",
                search_type=SearchType.HYBRID

            ),
            "Category3": Neo4jVector.from_existing_index(
                self.embedding_model,
                url=NEO4J_CONFIG["uri"],
                username=NEO4J_CONFIG["auth"][0],
                password=NEO4J_CONFIG["auth"][1],
                index_name="category3_vector_index",
                keyword_index_name="category3_fulltext_index",
                search_type=SearchType.HYBRID

            ),
            "Tag":Neo4jVector.from_existing_index(
                self.embedding_model,
                url=NEO4J_CONFIG["uri"],
                username=NEO4J_CONFIG["auth"][0],
                password=NEO4J_CONFIG["auth"][1],
                index_name="tag_vector_index",
                keyword_index_name="tag_fulltext_index",
                search_type=SearchType.HYBRID
            )
        }
        #定义Parser
        self.json_parser=JsonOutputParser()
        self.str_parser=StrOutputParser()

    #核心聊天服务流程
    def chat(self,question):
        #1。根据用户问题，llm然后生成初步的带有参数的cypher，参数为需要对其的实体，用param占位，后面对齐好在填入
        result=self._generate_cypher(question)
        entities_to_align=result["entities_to_align"]
        cypher=result["cypher_query"]
        print(cypher)
        print("对齐之前的实体名称：",entities_to_align)
        #2。embedding + similarity_search实体对齐（混合）
        aligned_entities=self._entity_align(entities_to_align)
        print("对齐之后：",aligned_entities)

        #3.graph执行cypher语句，查到查询结果
        cypher_result=self._execute_cypher(cypher,aligned_entities)
        print("查询结果：",cypher_result)
        #4.llm根据用户问题和查询结果生成答案
        answer=self._generate_answer(question,cypher_result)
        print("最终结果:",answer)
        return answer
    def _generate_cypher(self,question):
        #1.调用llm生成cypher，使用提示词
        template="""
                你是一个专业的Neo4j Cypher查询生成器。你的任务是根据用户问题生成一条Cypher查询语句，用于从知识图谱中获取回答用户问题所需的信息。

                用户问题：{question}

                知识图谱结构信息：{schema_info}

                要求：
                1. 生成参数化Cypher查询语句，用param_0, param_1等代替具体值
                2. 识别需要对齐的实体
                3. 必须严格使用以下JSON格式输出结果,输出不要有任何解释，只输出JSON格式结果
                {{
                  "cypher_query": "生成的Cypher语句",
                  "entities_to_align": [
                    {{
                      "param_name": "param_0",
                      "entity": "原始实体名称",
                      "label": "节点类型"
                    }}
                  ]
                }}"""

        prompt_template=PromptTemplate.from_template(template).format(question=question, schema_info=self.graph.schema)

        #得到模型输出
        output=self.llm.invoke(prompt_template)
        #解析成json
        output=self.json_parser.invoke(output)
        return output #到这里就生成了初步的基于客户问题的cypher
    # 2。similarity_search实体对齐（混合）
    def _entity_align(self,entities_to_align):
        for index,entity_to_align in enumerate(entities_to_align):
            label=entity_to_align["label"]
            entity=entity_to_align["entity"]
            # 如果LLM生成的label不在已定义的向量索引中，跳过，保留原始实体名
            if label not in self.neo4j_vectors:
                continue
            #下面调用向量搜索会返回k个document元组，这里【0】取第一个的元组中的page——content
            aligned_entity=self.neo4j_vectors[label].similarity_search(entity,k=1)[0].page_content

            entities_to_align[index]["entity"]=aligned_entity
        aligned_entities=entities_to_align

        return aligned_entities
    #3.用对齐的实体名称替换之前的param，执行cypher
    def _execute_cypher(self,cypher,aligned_entities):
        #提取新的entity值到对应的param_name中
        params={aligned_entity["param_name"]:aligned_entity["entity"] for aligned_entity in aligned_entities}
        #执行cypher
        return self.graph.query(cypher,params=params)

    #4.生成回答
    def _generate_answer(self,question,query_result):
        prompt=PromptTemplate.from_template(
            """
                你是一个电商智能客服，根据用户问题，以及数据库查询结果生成一段简洁、准确的自然语言回答。
                用户问题: {question}
                数据库返回结果: {query_result}
            """).format(question=question, query_result=query_result)
        output=self.llm.invoke(prompt)
        result=self.str_parser.invoke(output)
        return result


if __name__=="__main__":
    chat_service=ChatService()
    chat_service.chat("Apple都有哪些产品")
