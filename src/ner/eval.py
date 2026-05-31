import evaluate
from datasets import load_from_disk
from transformers import AutoModelForTokenClassification, AutoTokenizer, DataCollatorForTokenClassification, \
    EvalPrediction

from transformers import Trainer#这里一定要用huggingface中的trainer，不要用自己定义的
from configuration.config import *



model=AutoModelForTokenClassification.from_pretrained(CHECKPOINT_DIR/NER_DIR/'best.pt')
tokenizer=AutoTokenizer.from_pretrained(CHECKPOINT_DIR/NER_DIR/'best.pt')

data_collator=DataCollatorForTokenClassification(
    tokenizer=tokenizer,
    padding=True,
    return_tensors='pt'
)

#评价指标计算 loss,f1，pre,recall
seqeval=evaluate.load('seqeval')

def compute_metrics(prediction:EvalPrediction):#这个evalpred要传入四个参数，就是输入，预测值，标签，和损失值，前向传播后都有
    #
    logits=prediction.predictions  #预测分类分数
    preds=logits.argmax(axis=-1)#预测标签
    labels=prediction.label_ids #真实标签
    #将标签变成BIO，id2label
    unpad_preds=[]
    unpad_labels=[]
    #去掉填充，填充值在BIO中找不到
    for pred,label in zip(preds,labels):
        unpad_label=label[label !=-100]
        unpad_pred=pred[label != -100]#每对的索引多少是一样的

        #id2word，因为后面的seqval计算指标要标签而不是标签索引数字
        unpad_pred=[model.config.id2label[i] for i in unpad_pred]
        unpad_label=[model.config.id2label[i] for i in unpad_label]


        unpad_preds.append(unpad_pred)
        unpad_labels.append(unpad_label)

    result=seqeval.compute(predictions=unpad_preds,references=unpad_labels)
    return result


test_dataset=load_from_disk(PROCESSED_DIR/'test')



trainer=Trainer(
    model=model,
    data_collator=data_collator,
    compute_metrics=compute_metrics,
    eval_dataset=test_dataset

)

result=trainer.evaluate()
print(result)