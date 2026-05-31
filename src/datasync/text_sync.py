import torch

from utils import Neo4jWriter,MysqlReader
from ner.predict import Predict
from transformers import AutoTokenizer,AutoModelForTokenClassification
from configuration.config import *

class TextSynchronizer:
    def __init__(self):
        #初始化读入器，写入器
        self.reader = MysqlReader()
        self.writer = Neo4jWriter()
        #定义一个标签抽取器，本质就是Predict，使用他的extract方法
        self.extractor=self._init_extractor()

    def _init_extractor(self):
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        model=AutoModelForTokenClassification.from_pretrained(CHECKPOINT_DIR/NER_DIR/"best.pt")
        tokenizer=AutoTokenizer.from_pretrained(CHECKPOINT_DIR/NER_DIR/"best.pt")

        return Predict(model=model,tokenizer=tokenizer,device=device)

    #同步Tag标签
    #1. 提取mysql中的id和对应description
    def sync_tag(self):
        sql="""
            select id,description 
            from spu_info
        """
        spu_desc=self.reader.read(sql)
        #2.拆分id和的desc
        ids=[item["id"]for item in spu_desc]
        desc=[item["description"] for item in spu_desc]


        #3.提取所有tag
        tag_list=self.extractor.extract(desc)

        # for id,tag in zip(ids,tag_list):
        #     print(id,tag)

        #构tag节点的属性（id,name）,以及SPU->Tag的关系（start_id,end_id）
        tag_properties=[]
        relations=[]
        for id,tag in zip(ids,tag_list):
            #构建tag要输入的属性
            for index,tag in enumerate(tag):
                tag_id="-".join([str(id),str(index)])
                tag_property={"id":tag_id,"name":tag}
                tag_properties.append(tag_property)
            #构建relations
                relation={"start_id":id,"end_id":tag_id}
                relations.append(relation)


        #写入节点，关系
        self.writer.write_node(label="Tag",properties=tag_properties)
        self.writer.write_relations(relation_type="Have",relations=relations,start_label="SPU",end_label="Tag")


if __name__ == '__main__':
    TextSynchronizer().sync_tag()