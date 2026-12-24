# Ứng dụng web BidProof. CHƯA BUILD THỬ: máy phát triển không có Docker.
#   docker build -t bidproof .
#   docker run -p 8010:8010 -v bidproof-data:/data --env-file .env bidproof
# Chạy trên máy chủ thì bắt buộc đăng nhập, và phải đặt HTTPS phía trước (Nginx, Caddy hoặc cân bằng tải của VNPT Cloud).
# Tạo tài khoản quản trị một lần:  docker exec -it <tên> python -m bidproof.app create-admin <tên đăng nhập>
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt requirements-ai.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-ai.txt
COPY bidproof bidproof
COPY data data
COPY rules rules
COPY tools tools
ENV PYTHONUTF8=1 BIDPROOF_VAR=/data BIDPROOF_MODEL_DIR=/opt/model BIDPROOF_BROWSER=0 BIDPROOF_LOGIN=1 BIDPROOF_HOST=0.0.0.0 BIDPROOF_HTTPS=1 PORT=8010
RUN python tools/get_model.py && useradd -m app && mkdir -p /data && chown app /data
USER app
VOLUME /data
EXPOSE 8010
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8010/api/session', timeout=4)"
CMD ["python", "-m", "bidproof.app"]
