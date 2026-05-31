from configuration.config import *
from datasets import load_dataset, data_files
from transformers import BertForTokenClassification

from dotenv import load_dotenv
load_dotenv()
def process():
    #加载数据
    dataset=load_dataset('json',data_files=RAW_DATA_FILE)['train']
    # print(dataset)

    #去除多余列
    dataset=dataset.remove_columns(['id','annotator', 'annotation_id', 'created_at', 'updated_at', 'lead_time'])

    #划分数据集 这里这个划分函数只能划分train和test，要划分两次，把第二次划分得到的字典的值再给带第一次的字典
    dataset_dict=dataset.train_test_split(test_size=0.2)
    dataset_dict["test"],dataset_dict["val"]=dataset_dict['test'].train_test_split(test_size=0.5).values()

    #分词，id，tokennizer
    tokenizer=BertForTokenClassification.from_pretrained(MODEL_DIR)

    def encode(example):#这下面batched=false是因为这里没法分批编码，每一个都要从label里的text中获取标签来进行原text的bio编码
        #将文本数据转成字符列表，意思提前分词，不用tokennizer分了，因为后面bio是字符级的
        tokens=list(example['text'])
        #文本编码
        inputs=tokenizer(tokens,truncation=True,is_split_into_words=True)#is_solit_into_words等于ture意思不用分词了
        #进行实体标注，手动写bio标签形成labels，inputs中加入labels
        entities=example["label"]
        labels=[LABELS.index("O")]*len(tokens)#先出来一个全是o的label
        #b遍历每个tag，标记为”B“,"I","O"
        for entity in entities:
            start=entity["start"]
            end=entity["end"]
            labels[start:end]=[LABELS.index("B")]+[LABELS.index("I")]*(end-start-1)
        labels=[-100]+labels+[-100]
        inputs["labels"]=labels

        return inputs


    dataset_dict=dataset_dict.map(encode,batched=False,remove_columns=['text',"label"])
    print(dataset_dict["train"][0])


    #保存到文件
    dataset_dict.save_to_disk(PROCESSED_DIR)








if __name__ == '__main__':
    process()