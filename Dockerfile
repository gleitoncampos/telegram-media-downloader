# Telegram Media Downloader sob demanda (docker run --rm).
#
# Antes: mkdir -p ~/tmd-data ~/dl   (senão o Docker cria as pastas como root)
# Coloque o config.json (api_id e api_hash) em ~/tmd-data.
#
#   docker build -t tmd .
#
#   # 1) login, uma vez (pede telefone e código; saia no menu)
#   docker run -it --rm --user "$(id -u):$(id -g)" -v ~/tmd-data:/data -v ~/dl:/downloads tmd
#
#   # 2) escolher os canais (grava ~/tmd-data/ultimo_lote.json)
#   docker run -it --rm --user "$(id -u):$(id -g)" -v ~/tmd-data:/data -v ~/dl:/downloads tmd --prepare
#
#   # 3) baixar o lote em ~/dl (-t é só para a barra de progresso aparecer; sem ele a tela fica muda)
#   docker run -t --rm --user "$(id -u):$(id -g)" -v ~/tmd-data:/data -v ~/dl:/downloads tmd --resume
#   (com --resume --aguardar: se o rate limit interromper, espera 30 min e retoma sozinho, até 12 vezes)
#
# Segredo e estado ficam nos volumes, nunca na imagem.
# Base fixada por digest e dependências por constraints.txt: atualizar à mão de vez em quando (sem Dependabot aqui).
FROM python:3.12-slim@sha256:aa943ce411423c7582288f18707ff66eddcbaeb510502d747a72aeb34f30d159

WORKDIR /app

COPY requirements.txt constraints.txt ./
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt

COPY telegram_downloader.py google_drive_upload.py ./

RUN mkdir -p /data /downloads && chown 1000:1000 /data /downloads
# HOME no volume: "~" digitado no menu cai em /downloads, não em /tmp (que some com --rm)
ENV TMD_DATA_DIR=/data HOME=/downloads
VOLUME ["/data", "/downloads"]
USER 1000:1000
WORKDIR /downloads

ENTRYPOINT ["python", "/app/telegram_downloader.py"]
