#!/usr/bin/env bash
set -euo pipefail

# ======================
# Get name of the user 
# ======================
if [[ -n "${SUDO_USER:-}" ]]; then
  USER_NAME="$SUDO_USER"
elif [[ $EUID -eq 0 ]]; then
  echo "Error: no se pudo determinar el usuario original."
  echo "Ejecuta el script como usuario normal (no como root directo)."
  exit 1
else
  USER_NAME="$(whoami)"
fi

USER_HOME=$(getent passwd "$USER_NAME" | cut -d: -f6)

if [[ -z "$USER_HOME" || ! -d "$USER_HOME" ]]; then
  echo "Error: no se pudo obtener el home de $USER_NAME"
  exit 1
fi

# ======================
# Config
# ======================
MUSIC_BASE="/srv/navidrome"
MUSIC_DIR="$MUSIC_BASE/music"
MUSIC_INBOX="$MUSIC_BASE/inbox_music"
SCRIPTS_DIR="$USER_HOME/.local/scripts"
SYSTEMD_DIR="/etc/systemd/system"
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# ======================
# Getting root privileges 
# ======================
if [[ $EUID -ne 0 ]]; then
  echo "Este script necesita privilegios de root."
  echo "Reejecutando con sudo..."
  exec sudo "$0" "$@"
fi

echo "→ Instalando como root ($(whoami))"
echo "→ Usuario objetivo: $USER_NAME ($USER_HOME)"
echo

# ======================
# Music directories 
# ======================
echo "→ Creando directorios de música..."
mkdir -p "$MUSIC_DIR" "$MUSIC_INBOX"
chown -R "${USER_NAME}:${USER_NAME}" "$MUSIC_BASE"
chmod -R 755 "$MUSIC_BASE"
echo "  ✓ $MUSIC_BASE listo (propiedad de $USER_NAME)"

# ======================
# Scripts
# ======================
echo "→ Instalando script music-org..."
mkdir -p "$SCRIPTS_DIR"
ln -sf "$REPO_DIR/server/music-org" "$SCRIPTS_DIR/music-org"
chown -R "${USER_NAME}:${USER_NAME}" "$SCRIPTS_DIR"
echo "  ✓ Symlink creado en $SCRIPTS_DIR/music-org"

# ======================
# Systemd
# ======================
echo "→ Instalando unidades systemd..."

if [[ ! -d "$REPO_DIR/systemd" ]]; then
  echo "Error: no se encontró el directorio $REPO_DIR/systemd"
  exit 1
fi

cp "$REPO_DIR/systemd/"*.path "$SYSTEMD_DIR/"

echo "Generando unidad systemd.."
cat > "$SYSTEMD_DIR/music-to-navidrome.service" << EOF
[Unit]
Description=Organize albums folder for navidrome folder
DefaultDependencies=yes
StartLimitIntervalSec=60
StartLimitBurst=20

[Service]
ExecStart=$SCRIPTS_DIR/music-org
Type=oneshot
User=$USER_NAME

[Install]
WantedBy=multi-user.target
EOF

chown root:root "$SYSTEMD_DIR/inbox_music.path" "$SYSTEMD_DIR/music-to-navidrome.service"
chmod 644 "$SYSTEMD_DIR/inbox_music.path" "$SYSTEMD_DIR/music-to-navidrome.service"

echo "→ Habilitando y arrancando servicio..."
systemctl daemon-reload
systemctl enable --now inbox_music.path

echo
echo "✓ Instalación completada"
echo
echo "Usuario: $USER_NAME"
echo "Scripts: $SCRIPTS_DIR"
echo
echo "Comprueba el estado con:"
echo "  systemctl status inbox_music.path"
exit 0
