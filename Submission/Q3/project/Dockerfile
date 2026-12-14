FROM node:22-alpine

WORKDIR /app

# Install only production dependencies first (cached layer)
COPY package.json package-lock.json ./
RUN npm ci --omit=dev

COPY app.js server.js ./

ENV PORT=3000 NODE_ENV=production
EXPOSE 3000

# Run as the unprivileged "node" user
USER node

HEALTHCHECK --interval=15s --timeout=3s --retries=3 \
  CMD wget -qO- http://localhost:3000/health || exit 1

CMD ["node", "server.js"]
