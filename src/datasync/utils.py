import pymysql
from neo4j import GraphDatabase
from pymysql.cursors import DictCursor

from configuration.config import *

class MysqlReader:
    def __init__(self):
        self.connection=pymysql.connect(**MYSQL_CONFIG)#连接数据库
        self.cursor=self.connection.cursor(DictCursor)#dictcusor就是把查询到的每一条数据都返回成一个字典，最终是一起构成一个数组列表


    #查询mysqk，读取数据
    def read(self,sql):
        self.cursor.execute(sql)
        return self.cursor.fetchall()

    #关闭连接
    def close(self):

        self.cursor.close()
        self.connection.close()

#构建写入neo4j类
class Neo4jWriter:
    def __init__(self):
        self.driver=GraphDatabase.driver(**NEO4J_CONFIG)
    def write_node(self,properties:list[dict],label:str):
        cypher=f"""
            UNWIND $batch AS item
            MERGE (n:{label} {{id:item.id,name:item.name}})
        """
        self.driver.execute_query(cypher,batch=properties)

    def write_relations(self,start_label:str,end_label:str,relations:list[dict],relation_type:str):
        cypher=f"""
            UNWIND $batch AS item
            MATCH (n:{start_label} {{id:item.start_id}}),(m:{end_label} {{id:item.end_id}})
            MERGE (n)-[:{relation_type}]->(m)
        """
        self.driver.execute_query(cypher,batch=relations)


#写入neo4j工具类
if __name__ == '__main__':
    #定义sql查询器
    reader = MysqlReader()
    #定义nero4j写入器
    neo4j_writer = Neo4jWriter()

    #定义写入neo4j的driver
    # driver=GraphDatabase.driver(**NEO4J_CONFIG)
    #
 # 1 sql读取category1
    sql="""
        select id,name
        from
        base_category1

    """
    result = reader.read(sql)
    print(result)

    #写入neo4j,标签是category1，属性id,name
    # for item in result:
    #     cypher="""
    #         MERGE (:Category1 {id:$id,name:$name})
    #     """
    #     driver.execute_query(cypher,parameters_=item)
    #以上写入的方法太慢了，因为要一次循环发一次请求
    #unwind的neo4j子句代替循环
    neo4j_writer.write_node(result,"Category1")


#2  sql读取category2
    sql = """
        select id,name
        from
        base_category2

    """
    result2 = reader.read(sql)
    print(result2)
    #
    # cypher = """
    #     UNWIND $category2 as item
    #     MERGE (:Category2{id:item.id,name:item.name})
    #     """
    # driver.execute_query(cypher, category2=result)
    neo4j_writer.write_node(result2,"Category2")


#3  category2 -belong> category1
    #查询category2中的id和category_id
    sql = """
        select id as start_id,category1_id as end_id
        from
        base_category2

    """
    relations = reader.read(sql)
    print(relations)

    # cypher = """
    #     UNWIND $relations AS item
    #     MATCH (start:Category2 {id:item.start_id}),(end:Category1 {id:item.end_id})
    #     MERGE (start)-[:Belong]->(end)
    #     """
    # driver.execute_query(cypher,parameters_={"relations":relations})  # 这里一次就把所有sql中查到的数据传给neo4j了
    neo4j_writer.write_relations(relations=relations,start_label="Category2",end_label="Category1",relation_type="Belong")





