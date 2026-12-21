# Một Dockerfile cho cả hai cổng: docker build --build-arg APP=owner|staff
FROM node:20-alpine AS build
ARG APP=owner
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
ARG VITE_API_URL
ARG VITE_OWNER_URL
ARG VITE_STAFF_URL
ENV VITE_API_URL=$VITE_API_URL VITE_OWNER_URL=$VITE_OWNER_URL VITE_STAFF_URL=$VITE_STAFF_URL
RUN npm run build:${APP}

FROM nginx:alpine
ARG APP=owner
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist/${APP} /usr/share/nginx/html
