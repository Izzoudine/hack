import uuid
import requests
import time
import json
from datetime import datetime

ml_toolkit_url = 'http://localhost:4040'
payer_fsp = 'localhost'
payee_fsp = 'testingtoolkitdfsp'
payer_id = '22912345678'

def process_bulk_transfers(payments, transfers_per_bulk=1000):
    results = []
    num_bulks = (len(payments) + transfers_per_bulk - 1) // transfers_per_bulk
    session = requests.Session()
    
    print(f"\n{'='*60}")
    print(f"🚀 DÉBUT DU TRAITEMENT BULK")
    print(f"{'='*60}")
    print(f"Total paiements: {len(payments):,}")
    print(f"Nombre de batches: {num_bulks}")
    print(f"Taille par batch: {transfers_per_bulk}")
    print(f"{'='*60}\n")
    
    for bulk_num in range(num_bulks):
        start_idx = bulk_num * transfers_per_bulk
        end_idx = min(start_idx + transfers_per_bulk, len(payments))
        batch_payments = payments[start_idx:end_idx]
        
        bulk_transfer_id = str(uuid.uuid4())
        bulk_quote_id = str(uuid.uuid4())
        
        print(f"\n📦 Batch {bulk_num + 1}/{num_bulks} - {len(batch_payments)} paiements")
        print(f"   Quote ID: {bulk_quote_id[:8]}...")
        print(f"   Transfer ID: {bulk_transfer_id[:8]}...")
        
        individual_transfers = []
        individual_quotes = []
        payment_tracking = []
        
        for payment in batch_payments:
            transfer_id = str(uuid.uuid4())
            quote_id = str(uuid.uuid4())
            
            payment_tracking.append({
                'transfer_id': transfer_id,
                'quote_id': quote_id,
                'payment': payment
            })
            
            individual_transfers.append({
                "transferId": transfer_id,
                "transferAmount": {
                    "currency": payment['devise'],
                    "amount": f"{payment['montant']:.0f}" if payment['montant'] % 1 == 0 else f"{payment['montant']:.2f}".rstrip('0').rstrip('.')
                },
                "ilpPacket": "AYICbQAAAAAAAAPoHGcuYmx1ZWJhbmsubXNpc2RuLmJsdWVfYWNjXzGCAkRleUowY21GdWMyRmpkR2x2Ymtsa0lqb2lPV1kxWkRrM09UTXRNMlUxTnkwME9EZ3hMV0U1WVRBdE5UQmhOMlZpT0Rrek1EUXdJaXdpY1hWdmRHVkpaQ0k2SWpsbE5UaGxObVE0TFRCbU1UQXROREF4TmkwNE9ESXdMVEF4WVdObVltWmlNVE00WmlJc0luQmhlV1ZsSWpwN0luQmhjblI1U1dSSmJtWnZJanA3SW5CaGNuUjVTV1JVZVhCbElqb2lUVk5KVTBST0lpd2ljR0Z5ZEhsSlpHVnVkR2xtYVdWeUlqb2lZbXgxWlY5aFkyTmZNU0lzSW1aemNFbGtJam9pWW14MVpXSmhibXNpZlgwc0luQmhlV1Z5SWpwN0luQmhjblI1U1dSSmJtWnZJanA3SW5CaGNuUjVTV1JVZVhCbElqb2lUVk5KVTBST0lpd2ljR0Z5ZEhsSlpHVnVkR2xtYVdWeUlqb2laM0psWlc1ZllXTmpYekVpTENKbWMzQkpaQ0k2SW1keVpXVnVZbUZ1YXlKOWZTd2lZVzF2ZFc1MElqcDdJbU4xY25KbGJtTjVJam9pUlZWU0lpd2lZVzF2ZFc1MElqb2lNVEFpZlN3aWRISmhibk5oWTNScGIyNVVlWEJsSWpwN0luTmpaVzVoY25sdklqb2lSRVZRVDFOSlZDSXNJbWx1YVhScFlYUnZjaUk2SWxCQldVVlNJaXdpYVc1cGRHbGhkRzl5Vkhsd1pTSTZJa0pWVTBsT1JWTlRJbjE5AA",
                "condition": "STksBXN1-J5HnG_4owlzKnbmzCfiOlrKDPgiR-QZ7Kg"
            })
            
            individual_quotes.append({
                "quoteId": quote_id,
                "transactionId": transfer_id,
                "payee": {
                    "partyIdInfo": {
                        "partyIdType": "MSISDN",
                        "partyIdentifier": str(payment['valeur_id']),
                        "fspId": payee_fsp
                    },
                    "name": payment['nom_complet']
                },
                "amountType": "SEND",
                "amount": {
                    "currency": payment['devise'],
                    "amount": f"{payment['montant']:.0f}" if payment['montant'] % 1 == 0 else f"{payment['montant']:.2f}".rstrip('0').rstrip('.')
                },
                "transactionType": {
                    "scenario": "TRANSFER",
                    "initiator": "PAYER",
                    "initiatorType": "CONSUMER"
                }
            })
        
        bulk_quote_payload = {
            "bulkQuoteId": bulk_quote_id,
            "payer": {
                "partyIdInfo": {
                    "partyIdType": "MSISDN",
                    "partyIdentifier": payer_id,
                    "fspId": payer_fsp
                }
            },
            "geoCode": {"latitude": "8.0", "longitude": "48.5378"},
            "expiration": "2025-12-05T23:59:59.999Z",
            "individualQuotes": individual_quotes
        }
        
        headers = {
            'Content-Type': 'application/vnd.interoperability.bulkQuotes+json;version=1.0',
            'Accept': 'application/vnd.interoperability.bulkQuotes+json;version=1.0',
            'FSPIOP-Source': payer_fsp,
            'FSPIOP-Destination': payee_fsp,
            'Date': time.strftime('%a, %d %b %Y %H:%M:%S GMT', time.gmtime())
        }
        
        quote_success = False
        print(f"   📡 Envoi bulkQuote...")
        for attempt in range(3):
            response = session.post(f'{ml_toolkit_url}/bulkQuotes', headers=headers, json=bulk_quote_payload, timeout=30)
            if response.status_code in [200, 202]:
                quote_success = True
                print(f"   ✅ Quote réussie (HTTP {response.status_code})")
                break
            else:
                print(f"   ⚠️  Quote échec tentative {attempt + 1}/3 (HTTP {response.status_code})")
            time.sleep(1 + attempt)
        
        if quote_success:
            time.sleep(2)
            
            print(f"   📡 Envoi bulkTransfer...")
            bulk_transfer_payload = {
                "bulkTransferId": bulk_transfer_id,
                "bulkQuoteId": bulk_quote_id,
                "payerFsp": payer_fsp,
                "payeeFsp": payee_fsp,
                "individualTransfers": individual_transfers,
                "expiration": "2025-12-05T23:59:59.999Z"
            }
            
            headers['Content-Type'] = 'application/vnd.interoperability.bulkTransfers+json;version=1.0'
            headers['Accept'] = 'application/vnd.interoperability.bulkTransfers+json;version=1.0'
            
            transfer_success = False
            for attempt in range(3):
                response = session.post(f'{ml_toolkit_url}/bulkTransfers', headers=headers, json=bulk_transfer_payload, timeout=30)
                if response.status_code in [200, 202]:
                    transfer_success = True
                    print(f"   ✅ Transfer réussi (HTTP {response.status_code})")
                    break
                else:
                    print(f"   ⚠️  Transfer échec tentative {attempt + 1}/3 (HTTP {response.status_code})")
                time.sleep(1 + attempt)
            
            print(f"   📊 Résultat: {'SUCCESS' if transfer_success else 'FAILED'} - {len(batch_payments)} paiements")
            
            for pt in payment_tracking:
                results.append({
                    'bulk_id': bulk_transfer_id,
                    'transfer_id': pt['transfer_id'],
                    'id_value': pt['payment']['valeur_id'],
                    'name': pt['payment']['nom_complet'],
                    'amount': pt['payment']['montant'],
                    'currency': pt['payment']['devise'],
                    'status': 'SUCCESS' if transfer_success else 'FAILED',
                    'error': '' if transfer_success else f'Transfer failed: {response.status_code}'
                })
        else:
            for pt in payment_tracking:
                results.append({
                    'bulk_id': bulk_transfer_id,
                    'transfer_id': pt['transfer_id'],
                    'id_value': pt['payment']['valeur_id'],
                    'name': pt['payment']['nom_complet'],
                    'amount': pt['payment']['montant'],
                    'currency': pt['payment']['devise'],
                    'status': 'FAILED',
                    'error': f'Quote failed: {response.status_code}'
                })
        
        time.sleep(1)
    
    return results



