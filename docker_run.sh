#!/bin/bash

echo "======================================"
echo "启动parser 服务"
echo "======================================"

#获取 tag
tag=$1

if [ -z "$tag" ]; then
    echo "请输入tag"
    exit 1
fi

# 设置 1，2，3卡可用
export CUDA_VISIBLE_DEVICES=1,2,3

docker run -d --name parser-service -p 8001:8000 --gpus="all" \
  -v /data/models/parser:/data/models \
  -v /var/log/xiaoduo/:/var/log/xiaoduo/ \
  -v /opt/midd/parser/magic-pdf.json:/root/magic-pdf.json \
  -v /opt/midd/parser/.env:/app/parser/.env \
  -e "HF_ENDPOINT=https://hf-mirror.com" \
  --restart=always registry.cn-zhangjiakou.aliyuncs.com/xiaoduoai/iweaver-ai-parser:$tag