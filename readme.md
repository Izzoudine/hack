# Système de Transfert Bulk MojaLoop

## Configuration IMPORTANTE

### ✅ Modifications effectuées pour les callbacks réels

1. **bulk_transfer_processor.py**
   - Changé `payer_fsp = 'localhost'` (au lieu de 'itk-load-test-dfsp')
   - Supprimé la fonction `simulate_callback()` 
   - Supprimé l'appel threading pour simulation

2. **server.py**
   - Ajouté endpoint `PUT /bulkQuotes/<bulk_id>`
   - Ajouté endpoint `PUT /bulkTransfers/<bulk_id>`
   - Ces endpoints reçoivent les callbacks RÉELS du ml-testing-toolkit

3. **configs/ttk/spec_files/user_config.json**
   - Modifié `"CALLBACK_ENDPOINT": "http://host.docker.internal:5000"`

4. **docker-compose.yml**
   - Ajouté `extra_hosts` pour accès à l'hôte depuis Docker
   ```yaml
   extra_hosts:
     - "host.docker.internal:host-gateway"
     - "localhost:host-gateway"
   ```

### ⚠️ PAS D'AUTRES MODIFICATIONS NÉCESSAIRES

Tous les autres fichiers restent IDENTIQUES. Le système fonctionne maintenant avec des callbacks RÉELS.

---

## Démarrage sur VM

### 1. Démarrer le système
```bash
./start_system.ps1
```

### 2. OU manuellement
```bash
# Démarrer Docker
docker-compose up -d

# Attendre 20 secondes
Start-Sleep 20

# Démarrer Flask
python server.py
```

### 3. Tester
```bash
python test_100_lignes.py
```

---

## Vérification des callbacks

Dans les logs Flask, vous DEVEZ voir :
```
💬 QUOTE CALLBACK REÇU pour bulk ...
📞 TRANSFER CALLBACK REÇU pour bulk ...
State: ACCEPTED
✅ Success: X
```

Dans les logs Docker, vous DEVEZ voir 0 erreur :
```bash
docker logs sdk-ttk-ml-testing-toolkit-1 --tail 30
# Résultat attendu : "Received callback response 200 OK"
# AUCUNE ligne "Failed to send callback"
```

---

## Endpoints

- POST /transfer-bulk - Upload CSV
- GET /status/{bulk_id} - Statut du transfert
- PUT /bulkQuotes/{bulk_id} - Callback quote (toolkit)
- PUT /bulkTransfers/{bulk_id} - Callback transfer (toolkit)

---

## Résultat attendu

✅ Callbacks RÉELS du ml-testing-toolkit  
✅ 0 erreur dans docker logs  
✅ Rapports PDF générés  
✅ Fichier ZIP téléchargé  
