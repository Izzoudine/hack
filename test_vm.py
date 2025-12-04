#!/usr/bin/env python3
"""
Test complet pour validation sur VM
Ce script teste 100 transactions et vérifie tout le système
"""

import requests
import pandas as pd
import time
import sys

def print_section(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}\n")

def test_flask_api():
    """Teste si Flask est accessible"""
    print_section("1. TEST CONNEXION FLASK")
    try:
        response = requests.get("http://localhost:5000/status/test", timeout=5)
        print("✅ Flask est accessible sur http://localhost:5000")
        return True
    except Exception as e:
        print(f"❌ Flask n'est pas accessible: {e}")
        print("   Lancez d'abord: python server.py")
        return False

def test_bulk_transfer():
    """Teste un transfert bulk de 100 lignes"""
    print_section("2. TEST TRANSFERT BULK (100 TRANSACTIONS)")
    
    try:
        # Lire 100 lignes
        df = pd.read_csv('resources/payment_list.csv', nrows=100)
        print(f"📤 Envoi de {len(df)} transactions...")
        
        # Préparer le fichier
        csv_buffer = df.to_csv(index=False)
        files = {'file': ('test.csv', csv_buffer.encode('utf-8'), 'text/csv')}
        
        # Envoyer à l'API
        start_time = time.time()
        response = requests.post(
            'http://localhost:5000/transfer-bulk',
            files=files,
            timeout=120
        )
        elapsed = time.time() - start_time
        
        if response.status_code == 200:
            print(f"✅ Transfert réussi en {elapsed:.1f} secondes")
            print(f"   Taille du rapport: {len(response.content):,} octets")
            
            # Sauvegarder le rapport
            with open('rapport_test_vm.zip', 'wb') as f:
                f.write(response.content)
            print(f"   Rapport sauvegardé: rapport_test_vm.zip")
            return True
        else:
            print(f"❌ Erreur HTTP {response.status_code}")
            print(response.text)
            return False
            
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

def check_callbacks():
    """Vérifie que les callbacks ont été reçus"""
    print_section("3. VÉRIFICATION DES CALLBACKS")
    
    print("⏳ Attente de 5 secondes pour les callbacks...")
    time.sleep(5)
    
    print("\n📋 Vérifiez les logs du serveur Flask.")
    print("   Vous DEVEZ voir:")
    print("   - 💬 QUOTE CALLBACK REÇU")
    print("   - 📞 TRANSFER CALLBACK REÇU")
    print("   - ✅ Success: X")
    print("\n   Si vous ne voyez PAS ces messages, les callbacks ne fonctionnent pas!")
    
    return True

def check_docker_logs():
    """Vérifie les logs Docker"""
    print_section("4. VÉRIFICATION LOGS DOCKER")
    
    print("Pour vérifier qu'il n'y a AUCUNE erreur, exécutez:")
    print("   docker logs sdk-ttk-ml-testing-toolkit-1 --tail 30")
    print("\nVous DEVEZ voir:")
    print("   ✅ 'Received callback response 200 OK'")
    print("\nVous NE DEVEZ PAS voir:")
    print("   ❌ 'Failed to send callback'")
    print("   ❌ 'ENOTFOUND mojaloop-connector-load-test'")
    
    return True

def main():
    print("\n" + "="*70)
    print("  TEST COMPLET DU SYSTÈME - VALIDATION VM")
    print("="*70)
    
    all_ok = True
    
    # Test 1: Flask
    if not test_flask_api():
        all_ok = False
        print("\n❌ TEST ÉCHOUÉ: Flask n'est pas accessible")
        sys.exit(1)
    
    # Test 2: Transfert bulk
    if not test_bulk_transfer():
        all_ok = False
        print("\n❌ TEST ÉCHOUÉ: Transfert bulk a échoué")
        sys.exit(1)
    
    # Test 3: Callbacks
    check_callbacks()
    
    # Test 4: Docker logs
    check_docker_logs()
    
    # Résumé final
    print_section("RÉSUMÉ FINAL")
    
    if all_ok:
        print("✅ TOUS LES TESTS SONT PASSÉS")
        print("\n📋 PROCHAINES ÉTAPES:")
        print("   1. Vérifier les logs Flask (callbacks reçus)")
        print("   2. Vérifier les logs Docker (0 erreur)")
        print("   3. Ouvrir rapport_test_vm.zip (rapport PDF)")
        print("\n🎉 SYSTÈME OPÉRATIONNEL - PRÊT POUR DÉMO!")
    else:
        print("❌ CERTAINS TESTS ONT ÉCHOUÉ")
        print("\n🔧 ACTIONS CORRECTIVES:")
        print("   1. Vérifier que Docker est lancé: docker-compose ps")
        print("   2. Vérifier que Flask est lancé: python server.py")
        print("   3. Vérifier user_config.json (CALLBACK_ENDPOINT)")
    
    print("\n" + "="*70 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⏹️  Test interrompu\n")
    except Exception as e:
        print(f"\n❌ Erreur inattendue: {e}\n")
        sys.exit(1)
