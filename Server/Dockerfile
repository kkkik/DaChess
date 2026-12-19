FROM swift:6.0-jammy AS build
WORKDIR /src
COPY Models Models
COPY Engine Engine
COPY Server/main.swift Server/main.swift
RUN swiftc -O Models/*.swift Engine/*.swift Server/main.swift -o arbiter
FROM swift:6.0-jammy-slim
RUN apt-get update && apt-get install -y --no-install-recommends python3 && rm -rf /var/lib/apt/lists/*
WORKDIR /service
COPY --from=build /src/arbiter .
COPY Server/service.py .
USER 65534
ENV LISTEN=0.0.0.0
EXPOSE 9000
CMD ["python3","service.py"]
