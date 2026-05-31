from langchain_huggingface import HuggingFaceEmbeddings
from langchain_neo4j import Neo4jGraph, Neo4jVector

from configuration.config import *

class IndexUtil:
    def __init__(self):
        self.graph=Neo4jGraph(
            url=NEO4J_CONFIG["uri"],
            username=NEO4J_CONFIG["auth"][0],
            password=NEO4J_CONFIG["auth"][1],
        )

        #嵌入模型
        self.embedding_model=HuggingFaceEmbeddings(
            model_name="BAAI/bge-large-zh-v1.5",
            encode_kwargs={"normalize_embeddings": True}
        )
    #创建全文索引,传入索引名称，节点标签，属性
    def creat_fulltext_index(self,index_name,label,property):
        cypher=f"""
            CREATE FULLTEXT INDEX {index_name} IF NOT EXISTS
            FOR (n:{label}) ON EACH [n.{property}]
        """
        self.graph.query(cypher)
    #创建向量索引,需要传入，索引名，节点标签，生成向量的原属性（name）,以及嵌入向量属性
    def create_vector_index(self,index_name,label,source_property,embedding_property):
        #生成嵌入向量，并添加到节点属性中
        embedding_dim=self._add_embedding(label,source_property,embedding_property)

        cypher=f"""
            CREATE VECTOR INDEX {index_name} IF NOT EXISTS
            FOR (n:{label})
            ON (n.{embedding_property})
            OPTIONS {{
              indexConfig: {{
                `vector.dimensions`: {embedding_dim},
                `vector.similarity_function`: 'cosine'
              }}
            }}
        """

        self.graph.query(cypher)


    #内部函数，生成嵌入向量并添加到节点属性中，返回向量维度dim
    def _add_embedding(self,label,source_property,embedding_property):

        #1.查询所有节点对应的源属性值，作为嵌入模型的输入，还需要查出节点id
        cypher=f"""
            MATCH (n:{label})
            RETURN id(n) AS id,n.{source_property} AS text
            """
        results=self.graph.query(cypher)

        #2.获取查询的文本内容
        docs=[result['text'] for result in results if result['text']!=""]

        #3.调用嵌入模型，得到嵌入向量
        embeddings=self.embedding_model.embed_documents(docs)

        #4.将id和嵌入向量合成字典形式
        batch=[]
        for result,embedding in zip(results,embeddings):
            item={"id":result["id"],"embedding":embedding}
            batch.append(item)

        #5.执行cypher，按照id查节点，写入新的嵌入向量属性
        cypher=f"""
            UNWIND $batch as item
            MATCH (n:{label})
            WHERE id(n)=item.id
            SET n.{embedding_property}=item.embedding
            """
        self.graph.query(cypher,params={"batch":batch})

        return len(embeddings[0])#获取维度


if __name__ == '__main__':
    #创建了品牌的全文索引和向量索引
    indexUtil=IndexUtil()
    # indexUtil.creat_fulltext_index("trademark_fulltext_index","Trademark","name")
    # indexUtil.create_vector_index("trademark_vector_index","Trademark","name","embedding")
    # #
    # index_name = "trademark_vector_index"  # default index name
    # keyword_index_name = "trademark_fulltext_index"  # default keyword index name
    #
    # #使用混合索引查询相似实体
    # store = Neo4jVector.from_existing_index(
    #     indexUtil.embedding_model,
    #     url=NEO4J_CONFIG["uri"],
    #     username=NEO4J_CONFIG["auth"][0],
    #     password=NEO4J_CONFIG["auth"][1],
    #     index_name=index_name,
    #     keyword_index_name=keyword_index_name,
    #     search_type=SearchType.HYBRID,
    # )

    # result=store.similarity_search("Apple",k=1)#返回k个document元组组成的列表
    # print(result[0].page_content)
    # print(result)

    #商品名称SPU生成索引，sku也
    # indexUtil.creat_fulltext_index(index_name="spu_fulltext_index",label="SPU",property="name")
    # indexUtil.create_vector_index("spu_vector_index","SPU","name","embedding")
    #
    # indexUtil.creat_fulltext_index(index_name="sku_fulltext_index", label="SKU", property="name")
    # indexUtil.create_vector_index("sku_vector_index", "SKU", "name", "embedding")
    #
    # indexUtil.creat_fulltext_index(index_name="category1_fulltext_index", label="Category1", property="name")
    # indexUtil.create_vector_index("category1_vector_index", "Category1", "name", "embedding")
    #
    # indexUtil.creat_fulltext_index(index_name="category2_fulltext_index", label="Category2", property="name")
    # indexUtil.create_vector_index("category2_vector_index", "Category2", "name", "embedding")
    #
    # indexUtil.creat_fulltext_index(index_name="category3_fulltext_index", label="Category3", property="name")
    # indexUtil.create_vector_index("category3_vector_index", "Category3", "name", "embedding")
    #
    indexUtil.creat_fulltext_index(index_name="tag_fulltext_index",label="Tag",property="name")
    indexUtil.create_vector_index("tag_vector_index",label="Tag",source_property="name",embedding_property="embedding")