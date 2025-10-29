# 使用Python 3.11作为基础镜像
FROM registry.cn-zhangjiakou.aliyuncs.com/xiaoduoai/iweaver-ai-parser:base-v2

# 设置工作目录
WORKDIR /app/parser


# 复制requirements文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple/

# 复制应用代码
COPY . /app/parser

# 创建临时目录
RUN mkdir -p /tmp/parser

EXPOSE 8000

USER root

# 设置环境变量
ENV TORCH_HOME=/data/models/whisperx
ENV HF_HOME=/data/models/whisperx
ENV HF_ENDPOINT=https://hf-mirror.com

# 运行服务
CMD ["python3", "run.py"]