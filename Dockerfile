FROM node:20-alpine
WORKDIR /app
COPY package.json index.js config.json ./
ENV PORT=3000
EXPOSE 3000
CMD ["npm","start"]
