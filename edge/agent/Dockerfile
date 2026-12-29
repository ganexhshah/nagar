FROM rust:1.83-slim AS build
WORKDIR /app
COPY Cargo.toml ./
COPY src ./src
RUN cargo build --release

FROM debian:bookworm-slim
WORKDIR /app
COPY --from=build /app/target/release/nagar-edge-agent /usr/local/bin/nagar-edge-agent
ENTRYPOINT ["nagar-edge-agent"]
