FROM node:24-alpine AS base
ARG BUILD_TARGET
ARG NEXT_PUBLIC_BACKEND_URL

ENV PNPM_HOME="/pnpm"
ENV PATH="$PNPM_HOME:$PATH"

WORKDIR /app

COPY package.json pnpm-lock.yaml ./

RUN --mount=type=cache,id=pnpm,target=/pnpm/store corepack enable && pnpm install --frozen-lockfile

COPY . .


ENV BUILD_TARGET=${BUILD_TARGET}
ENV NEXT_PUBLIC_BACKEND_URL=${NEXT_PUBLIC_BACKEND_URL}


FROM base AS dev

EXPOSE 3000

CMD ["pnpm", "run", "dev"]

FROM base AS build

RUN pnpm run build



FROM node:24-alpine AS test

RUN apk update && apk upgrade && apk add dumb-init && adduser -D nextuser
USER nextuser

WORKDIR /app
COPY --chown=nextuser:nextuser --from=build /app/.next/standalone ./
COPY --chown=nextuser:nextuser --from=build /app/.next/static ./.next/static
COPY --chown=nextuser:nextuser --from=build /app/public ./public

EXPOSE 3000
ENV HOSTNAME="0.0.0.0" \
    PORT=3000 \
    NODE_ENV=test

CMD ["dumb-init", "node", "server.js"]

FROM node:24-alpine AS prod

WORKDIR /app
ENV HOSTNAME="0.0.0.0" \
    PORT=3000 \
    NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1

RUN apk update && apk add dumb-init && adduser -D nextuser
USER nextuser


COPY --chown=nextuser:nextuser --from=build /app/public ./public
COPY --chown=nextuser:nextuser --from=build /app/.next/standalone ./
COPY --chown=nextuser:nextuser --from=build /app/.next/static ./.next/static


CMD ["dumb-init", "node", "server.js"]
