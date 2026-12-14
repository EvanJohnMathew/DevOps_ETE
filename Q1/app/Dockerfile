FROM node:22-alpine
WORKDIR /app
COPY package.json server.js ./
ARG APP_VERSION=v1
ENV APP_VERSION=${APP_VERSION} PORT=3000
EXPOSE 3000
USER node
CMD ["node", "server.js"]
