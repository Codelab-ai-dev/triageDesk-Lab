FROM node:24-alpine

WORKDIR /app

EXPOSE 5173

# Dependencies are installed at startup into the frontend_node_modules named
# volume, so they persist across restarts and never touch the host.
CMD ["sh", "-c", "npm install --no-audit --no-fund && npm run dev"]
