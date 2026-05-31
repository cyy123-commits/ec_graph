
from utils import Neo4jWriter,MysqlReader

#构建同步器
class TableSynchronizer:
    def __init__(self):
        self.reader = MysqlReader()
        self.writer = Neo4jWriter()
    #1.分类信息
    def sync_category1(self):
        sql="""
            select id,name
            from base_category1
        """
        category1=self.reader.read(sql)
        self.writer.write_node(category1,"Category1")

    def sync_category2(self):
        sql="""
            select id,name
            from base_category2
        """
        category2=self.reader.read(sql)
        self.writer.write_node(category2,"Category2")

    def sync_category3(self):
        sql="""
            select id,name
            from base_category3
        """
        category3=self.reader.read(sql)
        self.writer.write_node(category3,"Category3")

    def sync_category2_to_category1(self):
        sql="""
            select id as start_id,category1_id as end_id
            from base_category2
        """
        category2_1=self.reader.read(sql)
        self.writer.write_relations("Category2","Category1",relations=category2_1,relation_type="Belong")


    def sync_category3_to_category2(self):
        sql="""
            select id as start_id,category2_id as end_id
            from base_category3
        """
        category3_2=self.reader.read(sql)
        self.writer.write_relations("Category3","Category2",relations=category3_2,relation_type="Belong")

    #2. 平台属性

    def sync_base_attr_name(self):
        sql="""
            select id, attr_name as name
            from base_attr_info
        """
        properties=self.reader.read(sql)
        self.writer.write_node(properties,"BaseAttrName")

    def sync_base_attr_value(self):
        sql="""
            select id, value_name as name
            from base_attr_value
        """
        properties=self.reader.read(sql)
        self.writer.write_node(properties,"BaseAttrValue")

    def sync_base_attr_name_to_value(self):
        sql="""
            select id as end_id,attr_id as start_id
            from base_attr_value
        """
        relations=self.reader.read(sql)
        self.writer.write_relations("BaseAttrName","BaseAttrValue",relations=relations,relation_type="Have")

    def category1_to_base_attr_name(self):
        sql="""
            select category_id as start_id,id as end_id
            from base_attr_info
            where category_level =1
        """
        relations=self.reader.read(sql)
        self.writer.write_relations("Category1","BaseAttrName",relations=relations,relation_type="Have")

    def category2_to_base_attr_name(self):
        sql = """
            select category_id as start_id,id as end_id
            from base_attr_info
            where category_level =2
        """
        relations = self.reader.read(sql)
        self.writer.write_relations("Category2", "BaseAttrName", relations=relations, relation_type="Have")

    def category3_to_base_attr_name(self):
        sql = """
            select category_id as start_id,id as end_id
            from base_attr_info
            where category_level =3
        """
        relations = self.reader.read(sql)
        self.writer.write_relations("Category3", "BaseAttrName", relations=relations, relation_type="Have")

    #3.商品信息 sku spu
    def sync_spu(self):
        sql="""
            select id,spu_name name
            from spu_info
            """
        properties=self.reader.read(sql)
        self.writer.write_node(properties,"SPU")

    def sync_sku(self):
        sql = """
            select id,sku_name name
            from sku_info
                """
        properties = self.reader.read(sql)
        self.writer.write_node(properties, "SKU")

    def sync_sku_to_spu(self):
        sql="""
            select id as start_id,spu_id as end_id
            from sku_info
            """
        relations = self.reader.read(sql)
        self.writer.write_relations(start_label="SKU",end_label="SPU",relations=relations,relation_type="Belong")

    def sync_spu_to_category3(self):
        sql="""
            select id as start_id,category3_id as end_id
            from spu_info
            """
        relations = self.reader.read(sql)
        self.writer.write_relations(start_label="SPU",end_label="Category3",relations=relations,relation_type="Belong")
    #4. 品牌信息
    def sync_trademark(self):
        sql="""
            select id,tm_name name
            from base_trademark
        """
        properties=self.reader.read(sql)
        self.writer.write_node(properties,"Trademark")

    def spu_to_trademark(self):
        sql="""
            select id as start_id,tm_id as end_id
            from spu_info
        """
        relations = self.reader.read(sql)
        self.writer.write_relations("SPU","Trademark",relations=relations,relation_type="Belong")


    #销售属性
    def sync_sale_name(self):
        sql="""
            select id,sale_attr_name name
            from spu_sale_attr
        """
        properties=self.reader.read(sql)
        self.writer.write_node(properties,"SaleName")

    def sync_sale_value(self):
        sql="""
            select id,sale_attr_value_name name
            from spu_sale_attr_value
        """
        properties=self.reader.read(sql)
        self.writer.write_node(properties,"SaleValue")

        #建立value与name的关系，由于关系比较多，需要两表spu_id和base_sale_attr_id联表查询
    def sync_sale_name_to_value(self):
        sql="""
            select n.id as start_id,v.id as end_id
            from spu_sale_attr_value v 
            join spu_sale_attr n
            on n.spu_id = v.spu_id 
            and n.base_sale_attr_id=v.base_sale_attr_id
        """
        relations = self.reader.read(sql)
        self.writer.write_relations("SaleName","SaleValue",relations=relations,relation_type="Have")

    def  sync_spu_to_sale_name(self):
        sql="""
            select spu_id as start_id,id as end_id
            from spu_sale_attr
            """
        relations=self.reader.read(sql)
        self.writer.write_relations("SPU","SaleName",relations,"Have")


    def sync_sku_sale_attr_value(self):
        sql="""
            select sku_id as start_id,sale_attr_value_id as end_id
            from sku_sale_attr_value
        """
        relations=self.reader.read(sql)
        self.writer.write_relations("SKU","SaleValue",relations,"Have")

    def sync_sku_base_attr_value(self):
        sql = """
              select sku_id as start_id,value_id as end_id
              from sku_attr_value
          """
        relations = self.reader.read(sql)
        self.writer.write_relations("SKU", "BaseAttrValue", relations, "Have")






if __name__ == '__main__':
    synchronizer=TableSynchronizer()
    #同步品类信息
    synchronizer.sync_category1()
    synchronizer.sync_category2()
    synchronizer.sync_category3()
    synchronizer.sync_category2_to_category1()
    synchronizer.sync_category3_to_category2()
    #同步平台属性
    synchronizer.sync_base_attr_name()
    synchronizer.sync_base_attr_value()
    synchronizer.sync_base_attr_name_to_value()
    synchronizer.category1_to_base_attr_name()
    synchronizer.category2_to_base_attr_name()
    synchronizer.category3_to_base_attr_name()
    #同步商品信息
    synchronizer.sync_spu()
    synchronizer.sync_sku()
    synchronizer.sync_sku_to_spu()
    synchronizer.sync_spu_to_category3()
    #同步品牌信息
    synchronizer.sync_trademark()
    synchronizer.spu_to_trademark()

    #同步销售属性相关信息
    synchronizer.sync_sale_name()
    synchronizer.sync_sale_value()
    synchronizer.sync_sale_name_to_value()
    synchronizer.sync_spu_to_sale_name()
    synchronizer.sync_sku_sale_attr_value()
    synchronizer.sync_sku_base_attr_value()


