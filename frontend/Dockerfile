FROM node:24-alpine

WORKDIR /app

COPY docker/dev-entrypoint.sh /usr/local/bin/dev-entrypoint

# Pre-create node_modules so a fresh named volume inherits the unprivileged
# owner, then drop root for good.
RUN mkdir node_modules && chown node:node /app /app/node_modules
USER node

EXPOSE 5173

ENTRYPOINT ["dev-entrypoint"]
CMD ["npm", "run", "dev"]
