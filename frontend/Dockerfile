# Development-mode image: runs the Vite dev server with hot reload.
# For a production build, run `npm run build` and serve the static
# `dist/` output from a proper web server / CDN instead of this image.
FROM node:20-slim
WORKDIR /app
COPY package.json package-lock.json* ./
RUN npm install
COPY . .
EXPOSE 5173
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
