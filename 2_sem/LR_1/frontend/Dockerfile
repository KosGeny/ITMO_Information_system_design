# Build stage
FROM node:20-alpine AS builder

WORKDIR /app

COPY package*.json ./
RUN npm install

COPY . .
RUN npm run build

# Production stage
FROM node:20-alpine

WORKDIR /app

COPY package*.json ./
RUN npm install

# Install http-proxy-middleware для проксирования API
RUN npm install http-proxy-middleware

COPY --from=builder /app/build ./build
COPY --from=builder /app/server.js ./

EXPOSE 3000

ENV NODE_ENV=production

CMD ["node", "server.js"]
