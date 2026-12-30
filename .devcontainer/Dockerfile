FROM ghcr.io/justintimejlew/dotfiles-devcontainer:latest

USER vscode
COPY mise.toml /tmp/homelab/mise.toml
RUN cd /tmp/homelab && mise trust && mise install
USER root
