import time
from datasets import load_dataset, load_from_disk

from transformers import (AutoTokenizer, AutoModelForTokenClassification, Trainer, TrainingArguments,
                        DataCollatorForTokenClassification, EvalPrediction, EarlyStoppingCallback)

from configuration.config import *
import evaluate
import seqeval

#1.加载分词器
tokenizer=AutoTokenizer.from_pretrained(MODEL_DIR)

#2.id2lanel，label2id标签映射
id2label={id:label for id,label in enumerate(LABELS)}
label2id={label:id for id,label in enumerate(LABELS)}

#3加载模型
model=AutoModelForTokenClassification.from_pretrained(
    MODEL_DIR,
    num_labels=len(LABELS),
    id2label=id2label,
    label2id=label2id,

)

#4加载数据集
train_dataset=load_from_disk(PROCESSED_DIR/"train")
val_dataset=load_from_disk(PROCESSED_DIR/"val")


#训练参数
args=TrainingArguments(
    output_dir=str(CHECKPOINT_DIR/NER_DIR),
    # logging_dir=str(LOGS_DIR/NER_DIR/time.strftime("%Y-%m-%d_%H-%M-%S")),这个版本不管用了

    num_train_epochs=EPOCHS,
    per_device_train_batch_size=BATCH_SIZE,
    learning_rate=LEARNING_RATE,

    save_strategy="steps",      #模型保存策略
    save_steps=SAVE_STEPS,
    save_total_limit=3,#最多保存几个检查点

    logging_strategy="steps",   #日志写入策略
    logging_steps=SAVE_STEPS,
    report_to="tensorboard",

    eval_strategy="steps",       #评价策略
    eval_steps=SAVE_STEPS,

    metric_for_best_model="eval_overall_f1",   #评价指标,这里用的是经过seqeval计算得到的指标
    greater_is_better=True,     #指标越高越好

    fp16=True, #开启混合精度计算

    load_best_model_at_end=True,#训练结束加载最优模型


)

#collate_fn 数据整理
data_collator=DataCollatorForTokenClassification(
    tokenizer=tokenizer,
    padding=True,
    return_tensors='pt',
    label_pad_token_id=-100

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
        unpad_pred=[id2label[i] for i in unpad_pred]
        unpad_label=[id2label[i] for i in unpad_label]


        unpad_preds.append(unpad_pred)
        unpad_labels.append(unpad_label)

    result=seqeval.compute(predictions=unpad_preds,references=unpad_labels)
    return result



#早停回调
early_stop=EarlyStoppingCallback(early_stopping_patience=40)

#5创建训练器
trainer=Trainer(
    model=model,
    train_dataset=train_dataset,
    eval_dataset=val_dataset,
    args=args,
    data_collator=data_collator,
    compute_metrics=compute_metrics,
    callbacks=[early_stop]

)


trainer.train()

trainer.save_model(CHECKPOINT_DIR/NER_DIR/"best.pt")