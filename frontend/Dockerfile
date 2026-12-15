# Frontend container for the Visual Attendance System dashboard.
# Multi-stage: build with Node, ship a minimal production image running the
# Next.js production server.
#
# Secrets and private backend URLs stay server-side:
#   - BACKEND_BASE_URL is read from the runtime environment by the proxy
#     (frontend/src/lib/server/handler.ts / proxy.ts).
#   - There is no NEXT_PUBLIC_BACKEND_BASE_URL in this image or config.

FROM node:24.11.0-bookworm AS build

WORKDIR /app

# Deterministic build: copy lockfile first, install, then source.
COPY frontend/package.json /app/package.json
COPY frontend/package-lock.json /app/package-lock.json

RUN npm ci

COPY frontend /app

# Use the actual production build command from the project's scripts.
RUN npm run build

# Production stage.
FROM node:24.11.0-bookworm

ENV NODE_ENV=production

WORKDIR /app

# `next start` needs the Next.js binary at runtime, and `next` is a regular
# dependency, so production dependencies are installed in this stage rather
# than copied from the build stage.
COPY frontend/package.json /app/package.json
COPY frontend/package-lock.json /app/package-lock.json
RUN npm ci --omit=dev && npm cache clean --force

# The production server also reads the project config at startup.
COPY frontend/next.config.ts /app/next.config.ts

EXPOSE 3000

# Next.js can listen on all interfaces inside the container, but no port is
# published except the frontend's; in the intended Compose topology the
# frontend is still the only public-facing service.

# Runtime user.
RUN useradd --create-home --shell /bin/bash appuser

# Copy only what the production server needs from the build stage.
COPY --from=build /app/.next /app/.next
COPY --from=build /app/public /app/public

# .next/cache is writable by the runtime user (next start may write there).
RUN chown -R appuser:appuser /app

USER appuser

HEALTHCHECK --interval=30s --timeout=10s --start-period=20s --retries=3 \
  CMD curl -fsS http://localhost:3000/ > /dev/null || exit 1

# Run Next.js directly as PID 1 so Docker's SIGTERM reaches the server
# without npm's lifecycle wrapper translating signal termination into exit 1.
CMD ["./node_modules/.bin/next", "start"]
