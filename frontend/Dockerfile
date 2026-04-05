FROM nginx:alpine

# 기본 nginx 설정 제거
RUN rm /etc/nginx/conf.d/default.conf

# 새로운 nginx 설정 파일 복사
COPY nginx.conf /etc/nginx/conf.d/

# 웹 파일들 복사
COPY index.html /usr/share/nginx/html/
COPY script.js /usr/share/nginx/html/

# 포트 노출
EXPOSE 80

# nginx 실행
CMD ["nginx", "-g", "daemon off;"]