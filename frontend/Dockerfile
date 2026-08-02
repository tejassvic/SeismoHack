FROM node:18

WORKDIR /app

# Accept API URL as build arg for production
ARG VITE_API_URL=http://localhost:9001
ENV VITE_API_URL=$VITE_API_URL

COPY package*.json ./
RUN npm install

COPY . .

RUN npm run build

RUN npm install -g serve
EXPOSE 9000
CMD ["serve", "-s", "dist", "-l", "9000"]