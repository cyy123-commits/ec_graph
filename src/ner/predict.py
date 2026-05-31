import torch

from configuration.config import *
from transformers import AutoModelForTokenClassification, AutoTokenizer


class Predict:
    def __init__(self,model,tokenizer,device):
        self.model = model
        self.model.to(device)
        self.model.eval()
        self.tokenizer = tokenizer
        self.device = device
    def predict(self,inputs:str | list[str]):
        is_str=isinstance(inputs,str)
        if is_str:
            inputs=[inputs]
        tokens_list=[list(input) for input in inputs]
        inputs_tensor=self.tokenizer(
            tokens_list,
            truncation=True,
            padding=True,
            is_split_into_words=True,
            return_tensors='pt'
        )
        inputs_tensor={ k:v.to(self.device) for k,v in inputs_tensor.items()}
        with torch.no_grad():
            outputs = self.model(**inputs_tensor)
            logits = outputs.logits
            preds=torch.argmax(logits,dim=-1).tolist()
            final_preds=[]
        for tokens,pred in zip(tokens_list,preds):
            pred=pred[1:len(tokens)+1]
            final_pred=[self.model.config.id2label[pred_id] for pred_id in pred]
            final_preds.append(final_pred)

        if is_str:
            return final_preds[0]
        return final_preds

    def extract(self,inputs:str | list[str]):
        is_str=isinstance(inputs,str)
        if is_str:
            inputs=[inputs]
        predictions=self.predict(inputs)
        #从当前列表中，抽取实体列表
        entities_list=[]
        for input,labels in zip(inputs,predictions):
            #调用内部函数，抽取一个数据样本的所有实体标签
            entities=self._extract_entities(list(input),labels)
            entities_list.append(entities)
        if is_str:
            return entities_list[0]
        return entities_list


    # def _extract_entities(self,tokens,labels):
    #     entities=[]#完整的实体存放
    #     current_entity=""#寻找到的一个未完整的实体
    #     for token,label in zip(tokens,labels):
    #         #如果标签是b，开始保存新的实体
    #         if label=='B':
    #             if current_entity!="":
    #                 entities.append(current_entity)#说明遇到了biii之后是b的情况，直接提交已经存在的实体就行
    #                 current_entity=token#直接覆盖
    #         #如果标签是i，继续追加实体内容
    #         elif label=='I':
    #             #遇到i前面是o的情况，肯定是预测错，不加到实体列表中，判断current为不为空，为空则是这种情况
    #             if current_entity!="":#判断current有东西才添加
    #                 current_entity+=token
    #         else:#遇到的label==O
    #             if current_entity!="":
    #                 entities.append(current_entity)
    #             current_entity=""#遇到o就清空
    #     #如果最后一个label是I，那就会出现current_enity中有实体没添加上，再次进行一次添加
    #     if current_entity!="":
    #         entities.append(current_entity)
    #     return entities
    def _extract_entities(self, tokens, labels):
        entities = []
        current_entity = ""

        for token, label in zip(tokens, labels):
            if label.startswith('B'):
                if current_entity != "":
                    entities.append(current_entity)
                current_entity = token

            elif label.startswith('I'):
                if current_entity != "":
                    current_entity += token

            else:
                if current_entity != "":
                    entities.append(current_entity)
                current_entity = ""

        if current_entity != "":
            entities.append(current_entity)

        return entities



def predict():
    model=AutoModelForTokenClassification.from_pretrained(str(CHECKPOINT_DIR/NER_DIR/'best.pt'))
    device=torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    tokenizer=AutoTokenizer.from_pretrained(CHECKPOINT_DIR/NER_DIR/'best.pt')

    predictor=Predict(model,tokenizer,device)

    input=["麦德龙德国进口双心多维叶黄素护眼营养软胶囊30粒x3盒眼干涩","380克x3袋装韩国风味炒粘糕辣酱炒年糕条韩式部队火锅辣酱"]

    # result=predict.predict(input)

    # for token,pred in zip(input,result):
    #     if pred != 'O':
    #         print(token,pred )

    #抽取实体
    entities=predictor.extract(input)
    print(entities)
if __name__=='__main__':
    predict()