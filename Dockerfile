# Ứng dụng web ClauseBid. CHƯA BUILD THỬ: máy phát triển không có Docker.
#   docker build -t clausebid .
#   docker run -p 8010:8010 -v clausebid-data:/data --env-file .env clausebid
# Chạy trên máy chủ thì bắt buộc đăng nhập, và phải đặt HTTPS phía trước (Nginx, Caddy hoặc cân bằng tải của VNPT Cloud).
# Tạo tài khoản quản trị một lần:  docker exec -it <tên> python -m clausebid.app create-admin <tên đăng nhập>
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt requirements-ai.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-ai.txt
COPY clausebid clausebid
COPY data data
COPY rules rules
COPY tools tools
ENV PYTHONUTF8=1 CLAUSEBID_VAR=/data CLAUSEBID_MODEL_DIR=/opt/model CLAUSEBID_BROWSER=0 CLAUSEBID_LOGIN=1 CLAUSEBID_HOST=0.0.0.0 CLAUSEBID_HTTPS=1 PORT=8010
RUN python tools/get_model.py && useradd -m app && mkdir -p /data && chown app /data
USER app
VOLUME /data
EXPOSE 8010
HEALTHCHECK CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8010/api/session', timeout=4)"
CMD ["python", "-m", "clausebid.app"]
