from flask import Flask, request, jsonify, send_file
import pandas as pd
from datetime import datetime
from io import BytesIO, StringIO
from bulk_transfer_processor import process_bulk_transfers
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.units import cm
import csv
import zipfile
import threading
import time
import uuid

app = Flask(__name__)

# Stocker les résultats des callbacks
callback_results = {}

@app.route('/bulkQuotes/<bulk_id>', methods=['PUT'])
def receive_quote_callback(bulk_id):
    """Endpoint pour recevoir les callbacks bulkQuotes du toolkit"""
    data = request.json
    
    print(f"\n{'='*60}")
    print(f"💬 QUOTE CALLBACK REÇU pour bulk {bulk_id[:8]}...")
    print(f"{'='*60}")
    print(f"Expiration: {data.get('expiration')}")
    
    individual_quotes = data.get('individualQuoteResults', [])
    print(f"📊 Nombre de quotes: {len(individual_quotes)}")
    print(f"{'='*60}\n")
    
    return jsonify({'status': 'received'}), 200


@app.route('/bulkTransfers/<bulk_id>', methods=['PUT'])
def receive_transfer_callback(bulk_id):
    """Endpoint pour recevoir les callbacks bulkTransfers du toolkit"""
    data = request.json
    
    print(f"\n{'='*60}")
    print(f"📞 TRANSFER CALLBACK REÇU pour bulk {bulk_id[:8]}...")
    print(f"{'='*60}")
    print(f"State: {data.get('bulkTransferState')}")
    print(f"Timestamp: {data.get('completedTimestamp')}")
    
    # Compter succès/échecs
    results = data.get('individualTransferResults', [])
    success = sum(1 for r in results if r.get('transferState') == 'COMMITTED')
    failed = len(results) - success
    
    print(f"✅ Success: {success}")
    print(f"❌ Failed: {failed}")
    print(f"{'='*60}\n")
    
    # Stocker pour consultation
    callback_results[bulk_id] = {
        'state': data.get('bulkTransferState'),
        'success': success,
        'failed': failed,
        'timestamp': data.get('completedTimestamp'),
        'results': results
    }
    
    return jsonify({'status': 'received'}), 200


@app.route('/bulkTransfers/<bulk_id>/callback', methods=['PUT'])
def receive_callback(bulk_id):
    """Endpoint pour recevoir les callbacks MojaLoop simulés (ancien système)"""
    data = request.json
    
    print(f"\n{'='*60}")
    print(f"📞 CALLBACK REÇU pour bulk {bulk_id[:8]}...")
    print(f"{'='*60}")
    print(f"State: {data.get('bulkTransferState')}")
    print(f"Timestamp: {data.get('completedTimestamp')}")
    
    # Compter succès/échecs
    results = data.get('individualTransferResults', [])
    success = sum(1 for r in results if r.get('transferState') == 'COMMITTED')
    failed = len(results) - success
    
    print(f"✅ Success: {success}")
    print(f"❌ Failed: {failed}")
    print(f"{'='*60}\n")
    
    # Stocker pour consultation
    callback_results[bulk_id] = {
        'state': data.get('bulkTransferState'),
        'success': success,
        'failed': failed,
        'timestamp': data.get('completedTimestamp'),
        'results': results
    }
    
    return jsonify({'status': 'received'}), 200


@app.route('/status/<bulk_id>', methods=['GET'])
def get_status(bulk_id):
    """Consulter le résultat d'un callback"""
    if bulk_id in callback_results:
        return jsonify(callback_results[bulk_id])
    else:
        return jsonify({'status': 'pending', 'message': 'No callback received yet'}), 202

@app.route('/transfer-bulk', methods=['POST'])
def process_csv():
    if 'file' not in request.files:
        return jsonify({'error': 'Aucun fichier'}), 400
    
    file = request.files['file']
    uncorrect_rows = []
    correct_rows = []
    
    try:
        # 10,000 transactions en 10 batches de 1000
        df = pd.read_csv(file, encoding='utf-8', on_bad_lines='skip', dtype={'valeur_id': str}, nrows=10000)

        for index, row in df.iterrows():
            errors = []
            
            if row["type_id"] != "PERSONAL_ID":
                errors.append("type_id")
            
            valeur_id = str(row["valeur_id"]).strip()
            if not valeur_id.isdigit() or len(valeur_id) != 10:
                errors.append("valeur_id")
            
            if row["devise"] != "XOF":
                errors.append("devise")
            
            try:
                montant = float(row["montant"])
                if montant <= 0:
                    errors.append("montant")
            except:
                errors.append("montant")

            if pd.isna(row["nom_complet"]) or not isinstance(row["nom_complet"], str):
                errors.append("nom_complet")

            if errors:
                uncorrect_rows.append({
                    "nom_complet": row["nom_complet"] if not pd.isna(row["nom_complet"]) else "",
                    "montant": row["montant"] if not pd.isna(row["montant"]) else "",
                    "devise": row["devise"] if not pd.isna(row["devise"]) else "",
                    "valeur_id": str(row["valeur_id"]).strip() if not pd.isna(row["valeur_id"]) else "",
                    "type_id": row["type_id"] if not pd.isna(row["type_id"]) else "",
                    "errors": ", ".join(errors)
                })
            else:
                correct_rows.append({
                    "valeur_id": valeur_id,
                    "nom_complet": row["nom_complet"],
                    "montant": float(row["montant"]),
                    "devise": row["devise"]
                })

        if correct_rows:
            transfer_results = process_bulk_transfers(correct_rows)
            
            failed_transfers = [t for t in transfer_results if t['status'] == 'FAILED']
            success_count = len([t for t in transfer_results if t['status'] == 'SUCCESS'])
            
            # Créer le PDF avec le résumé
            pdf_buffer = BytesIO()
            doc = SimpleDocTemplate(pdf_buffer, pagesize=A4)
            elements = []
            styles = getSampleStyleSheet()
            
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.HexColor('#1f4788'),
                spaceAfter=30,
                alignment=1
            )
            
            elements.append(Paragraph("RAPPORT DE TRANSFERT BULK", title_style))
            elements.append(Spacer(1, 0.5*cm))
            
            total_errors = len(uncorrect_rows) + len(failed_transfers)
            error_pct = (total_errors / len(df) * 100) if len(df) > 0 else 0
            
            summary_data = [
                ['RÉSUMÉ', ''],
                ['Total de lignes dans le fichier:', str(len(df))],
                ['Lignes valides:', str(len(correct_rows))],
                ['Lignes invalides (erreur de champs):', f"{len(uncorrect_rows)} ({len(uncorrect_rows)/len(df)*100:.2f}%)"],
                ['Transactions réussies:', str(success_count)],
                ['Transactions échouées:', f"{len(failed_transfers)} ({len(failed_transfers)/len(df)*100:.2f}%)"],
                ['Total erreurs:', f"{total_errors} ({error_pct:.2f}%)"],
                ['Date:', datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
            ]
            
            summary_table = Table(summary_data, colWidths=[12*cm, 5*cm])
            summary_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4472C4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 14),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 11),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
            ]))
            
            elements.append(summary_table)
            elements.append(Spacer(1, 0.8*cm))
            
            # Détails des erreurs de validation par type
            if uncorrect_rows:
                error_breakdown = {}
                for item in uncorrect_rows:
                    fields = item['errors'].split(', ')
                    for field in fields:
                        error_breakdown[field] = error_breakdown.get(field, 0) + 1
                
                subtitle_style = ParagraphStyle(
                    'Subtitle',
                    parent=styles['Heading2'],
                    fontSize=14,
                    textColor=colors.HexColor('#1f4788'),
                    spaceAfter=10
                )
                
                elements.append(Paragraph("DÉTAIL DES ERREURS DE VALIDATION", subtitle_style))
                elements.append(Spacer(1, 0.3*cm))
                
                error_data = [['TYPE D\'ERREUR', 'NOMBRE', 'POURCENTAGE']]
                for field, count in sorted(error_breakdown.items(), key=lambda x: x[1], reverse=True):
                    pct = (count / len(uncorrect_rows) * 100) if len(uncorrect_rows) > 0 else 0
                    field_name = {
                        'valeur_id': 'valeur_id invalide',
                        'devise': 'devise invalide',
                        'montant': 'montant invalide',
                        'nom_complet': 'nom_complet manquant',
                        'type_id': 'type_id invalide'
                    }.get(field, field)
                    error_data.append([field_name, str(count), f"{pct:.1f}%"])
                
                error_table = Table(error_data, colWidths=[9*cm, 4*cm, 4*cm])
                error_table.setStyle(TableStyle([
                    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#ED7D31')),
                    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                    ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
                    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                    ('FONTSIZE', (0, 0), (-1, 0), 12),
                    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                    ('GRID', (0, 0), (-1, -1), 1, colors.black),
                    ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                    ('FONTSIZE', (0, 1), (-1, -1), 10),
                    ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.lightgrey])
                ]))
                
                elements.append(error_table)
            doc.build(elements)
            pdf_buffer.seek(0)
            
            # Créer le CSV avec les erreurs
            csv_buffer = StringIO()
            csv_writer = csv.writer(csv_buffer)
            
            # En-tête du CSV
            csv_writer.writerow(['TYPE_ERREUR', 'ERREUR', 'TRANSACTION_ID', 'NOM_COMPLET', 'MONTANT', 'DEVISE', 'VALEUR_ID', 'TYPE_ID', 'CHAMPS_INVALIDES'])
            
            # Erreurs de validation
            for item in uncorrect_rows:
                csv_writer.writerow([
                    'VALIDATION',
                    'Champs invalides dans le CSV',
                    '',
                    item['nom_complet'],
                    item['montant'],
                    item['devise'],
                    item['valeur_id'],
                    item['type_id'],
                    item['errors']
                ])
            
            # Erreurs de transfert
            for item in failed_transfers:
                csv_writer.writerow([
                    'TRANSFERT',
                    item['error'],
                    item['transfer_id'],
                    item['name'],
                    item['amount'],
                    item['currency'],
                    item['id_value'],
                    'PERSONAL_ID',
                    ''
                ])
            
            csv_buffer.seek(0)
            
            # Créer un fichier ZIP avec les deux fichiers
            zip_buffer = BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                zip_file.writestr('resume.pdf', pdf_buffer.getvalue())
                zip_file.writestr('erreurs.csv', csv_buffer.getvalue().encode('utf-8'))
            
            zip_buffer.seek(0)
            zip_data = zip_buffer.getvalue()
            
            return send_file(
                BytesIO(zip_data),
                mimetype='application/zip',
                as_attachment=True,
                download_name=f'rapport_transfert_{datetime.now().strftime("%Y%m%d_%H%M%S")}.zip'
            )
        
        result = {
            'total_rows': len(df),
            'correct_rows': len(correct_rows),
            'incorrect_rows': len(uncorrect_rows),
            'correct_data': correct_rows,
            'incorrect_data': uncorrect_rows
        }
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=False, host='0.0.0.0', port=5000)