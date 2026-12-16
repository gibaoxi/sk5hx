FROM node:20-alpine
WORKDIR /app
RUN apk add --no-cache bash curl tar openssl
COPY package.json index.js config.json ./
ENV PORT=3000
EXPOSE 3000
CMD ["npm","start"]
