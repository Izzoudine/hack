#!/bin/sh

# Créer un répertoire temporaire
mkdir -p /tmp/html
cp -r /usr/share/nginx/html/* /tmp/html/

# Remplacer l'URL de l'API dans les fichiers JavaScript
find /tmp/html -type f -name "*.js" -exec sed -i 's|http://ml-testing-toolkit:5050|http://localhost:6060/api|g' {} \;
find /tmp/html -type f -name "*.js" -exec sed -i 's|ml-testing-toolkit:5050|localhost:6060/api|g' {} \;

# Copier les fichiers modifiés
cp -r /tmp/html/* /usr/share/nginx/html/

echo "Files modified"

# Afficher la config nginx active
echo "Nginx config:"
cat /etc/nginx/conf.d/default.conf

# Reload nginx config
nginx -s reload 2>/dev/null || true

# Démarrer nginx
sh /usr/share/nginx/start.sh
