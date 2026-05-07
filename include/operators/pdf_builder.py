"""
Construction du PDF visuel de la facture.
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from typing import Dict
import io


def build_pdf(data: Dict, output_path: str) -> None:
    """
    Génère le PDF visuel de la facture.
    
    Args:
        data: Données Factur-X mappées
        output_path: Chemin du PDF à créer
    """
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        leftMargin=20*mm,
        rightMargin=20*mm,
        topMargin=15*mm,
        bottomMargin=15*mm
    )
    
    styles = getSampleStyleSheet()
    story = []
    
    # En-tête
    header_data = [[
        Paragraph(f"<b>{data['vendeur']['nom']}</b><br/>{data['vendeur']['adresse']['ligne1']}<br/>{data['vendeur']['adresse']['code_postal']} {data['vendeur']['adresse']['ville']}<br/>SIREN: {data['vendeur']['siren']}", styles['Normal']),
        Paragraph(f"<font size=22><b>FACTURE</b></font><br/>{data['numero']}", styles['Heading1'])
    ]]
    header_table = Table(header_data, colWidths=[110*mm, 60*mm])
    story.append(header_table)
    story.append(Spacer(1, 10*mm))
    
    # Client
    story.append(Paragraph(f"<b>Client:</b> {data['acheteur']['nom']}", styles['Normal']))
    story.append(Paragraph(f"{data['acheteur']['adresse']['ligne1']}, {data['acheteur']['adresse']['code_postal']} {data['acheteur']['adresse']['ville']}", styles['Normal']))
    story.append(Spacer(1, 10*mm))
    
    # Dates
    story.append(Paragraph(f"Date: {data['date_emission']} | Échéance: {data['date_echeance']}", styles['Normal']))
    story.append(Spacer(1, 5*mm))
    
    # Lignes
    lignes_data = [['Désignation', 'Qté', 'P.U. HT', 'TVA', 'Total HT']]
    for ligne in data['lignes']:
        lignes_data.append([
            ligne['nom'],
            f"{ligne['quantite']:.2f}",
            f"{ligne['prix_unitaire']:.2f} €",
            f"{ligne['taux_tva']:.0f}%",
            f"{ligne['montant_ht']:.2f} €"
        ])
    
    lignes_table = Table(lignes_data, colWidths=[80*mm, 20*mm, 25*mm, 15*mm, 30*mm])
    lignes_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1a4d8f')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('ALIGN', (1,0), (-1,-1), 'RIGHT'),
        ('GRID', (0,0), (-1,-1), 0.5, colors.grey)
    ]))
    story.append(lignes_table)
    story.append(Spacer(1, 10*mm))
    
    # Totaux
    totaux_data = [
        ['Total HT', f"{data['totaux']['ht']:.2f} €"],
        ['TVA', f"{data['totaux']['tva']:.2f} €"],
        ['Total TTC', f"{data['totaux']['ttc']:.2f} €"],
        ['Net à payer', f"{data['totaux']['a_payer']:.2f} €"]
    ]
    totaux_table = Table(totaux_data, colWidths=[40*mm, 30*mm])
    totaux_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'RIGHT'),
        ('FONTNAME', (0,3), (-1,3), 'Helvetica-Bold'),
        ('BACKGROUND', (0,3), (-1,3), colors.HexColor('#1a4d8f')),
        ('TEXTCOLOR', (0,3), (-1,3), colors.white)
    ]))
    
    container = Table([["", totaux_table]], colWidths=[100*mm, 70*mm])
    story.append(container)
    
    # Construire
    doc.build(story)