"""
Générateur de PDF visuel pour les factures.
Utilise reportlab pour créer un PDF professionnel.
"""
from typing import Dict
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
import logging

logger = logging.getLogger(__name__)


def build_pdf(data: Dict, output_path: str) -> str:
    """
    Génère un PDF visuel de la facture.
    
    Args:
        data: Données normalisées par facturx_mapper
        output_path: Chemin du fichier PDF à créer
        
    Returns:
        str: Chemin du PDF généré
    """
    # Créer le document PDF
    doc = SimpleDocTemplate(
        output_path,
        pagesize=A4,
        rightMargin=20*mm,
        leftMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm
    )
    
    # Container pour les éléments
    elements = []
    
    # Styles
    styles = getSampleStyleSheet()
    
    # Style titre
    style_title = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        textColor=colors.HexColor('#1a1a1a'),
        spaceAfter=12,
        alignment=TA_CENTER
    )
    
    # Style normal
    style_normal = ParagraphStyle(
        'CustomNormal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#333333')
    )
    
    # Style gras
    style_bold = ParagraphStyle(
        'CustomBold',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.HexColor('#000000'),
        fontName='Helvetica-Bold'
    )
    
    # Style pour les cellules de description
    style_cell = ParagraphStyle(
        'CellStyle',
        fontSize=9,
        leading=11,
        textColor=colors.HexColor('#333333')
    )
    
    # 1. TITRE
    elements.append(Paragraph("FACTURE", style_title))
    elements.append(Spacer(1, 10*mm))
    
    # 2. INFORMATIONS FACTURE
    facture_info = [
        [Paragraph(f"<b>Numéro :</b> {data['facture']['numero']}", style_normal),
         Paragraph(f"<b>Date :</b> {_format_date_display(data['facture']['date_emission'])}", style_normal)],
        [Paragraph(f"<b>Devise :</b> {data['facture']['devise']}", style_normal),
         Paragraph(f"<b>Échéance :</b> {_format_date_display(data['facture']['date_echeance']) if data['facture']['date_echeance'] else 'N/A'}", style_normal)]
    ]
    
    facture_table = Table(facture_info, colWidths=[90*mm, 90*mm])
    facture_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f0f0f0')),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(facture_table)
    elements.append(Spacer(1, 10*mm))
    
    # 3. VENDEUR ET ACHETEUR
    parties_data = [
        [Paragraph("<b>VENDEUR</b>", style_bold), Paragraph("<b>ACHETEUR</b>", style_bold)],
        [
            _build_party_info(data['vendeur']),
            _build_party_info(data['acheteur'])
        ]
    ]
    
    parties_table = Table(parties_data, colWidths=[90*mm, 90*mm])
    parties_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0066cc')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 11),
        ('PADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
    ]))
    elements.append(parties_table)
    elements.append(Spacer(1, 10*mm))
    
    # 4. LIGNES DE FACTURE
    elements.append(Paragraph("<b>DÉTAIL DE LA FACTURE</b>", style_bold))
    elements.append(Spacer(1, 3*mm))
    
    lignes_data = [['#', 'Description', 'Qté', 'Unité', 'P.U. HT', 'TVA', 'Total HT']]
    
    for ligne in data['lignes']:
        lignes_data.append([
            str(ligne['numero']),
            Paragraph(ligne['nom'], style_cell),  # Utiliser Paragraph pour le wrap
            ligne['quantite'],
            ligne['unite'],
            f"{ligne['prix_unitaire']} €",
            f"{ligne['taux_tva']}%",
            f"{ligne['montant_net']} €"
        ])
    
    lignes_table = Table(lignes_data, colWidths=[8*mm, 55*mm, 18*mm, 18*mm, 25*mm, 20*mm, 26*mm])
    lignes_table.setStyle(TableStyle([
        # En-tête
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0066cc')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
        
        # Corps
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('ALIGN', (0, 1), (0, -1), 'CENTER'),  # Numéro centré
        ('ALIGN', (2, 1), (-1, -1), 'RIGHT'),  # Chiffres à droite
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),  # Alignement vertical au milieu
        
        # Bordures
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('PADDING', (0, 0), (-1, -1), 6),
        
        # Alternance de couleurs
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f9f9f9')]),
    ]))
    elements.append(lignes_table)
    elements.append(Spacer(1, 8*mm))
    
    # 5. TOTAUX
    totaux_data = [
        ['Total HT', f"{data['totaux']['total_ht']} €"],
        ['Total TVA', f"{data['totaux']['total_tva']} €"],
        ['', ''],
        ['TOTAL TTC', f"{data['totaux']['total_ttc']} €"],
        ['Net à payer', f"{data['totaux']['net_a_payer']} €"]
    ]
    
    totaux_table = Table(totaux_data, colWidths=[130*mm, 40*mm])
    totaux_table.setStyle(TableStyle([
        # Lignes normales
        ('ALIGN', (0, 0), (0, -1), 'RIGHT'),
        ('ALIGN', (1, 0), (1, -1), 'RIGHT'),
        ('FONTNAME', (0, 0), (-1, 2), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, 2), 10),
        ('PADDING', (0, 0), (-1, -1), 6),
        
        # Ligne vide de séparation
        ('LINEABOVE', (0, 2), (-1, 2), 1, colors.grey),
        
        # Total TTC (gras et plus grand)
        ('FONTNAME', (0, 3), (-1, 3), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 3), (-1, 3), 12),
        ('BACKGROUND', (0, 3), (-1, 3), colors.HexColor('#e6f2ff')),
        
        # Net à payer (très gras)
        ('FONTNAME', (0, 4), (-1, 4), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 4), (-1, 4), 14),
        ('TEXTCOLOR', (0, 4), (-1, 4), colors.HexColor('#0066cc')),
        ('BACKGROUND', (0, 4), (-1, 4), colors.HexColor('#cce5ff')),
        
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(totaux_table)
    elements.append(Spacer(1, 10*mm))
    
    # 6. DÉTAIL TVA
    if data['tva']:
        elements.append(Paragraph("<b>DÉTAIL TVA</b>", style_bold))
        elements.append(Spacer(1, 3*mm))
        
        tva_data = [['Taux TVA', 'Base HT', 'Montant TVA']]
        for tva in data['tva']:
            tva_data.append([
                f"{tva['taux']}%",
                f"{tva['base']} €",
                f"{tva['montant']} €"
            ])
        
        tva_table = Table(tva_data, colWidths=[60*mm, 60*mm, 50*mm])
        tva_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#0066cc')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('PADDING', (0, 0), (-1, -1), 6),
        ]))
        elements.append(tva_table)
        elements.append(Spacer(1, 10*mm))
    
    # 7. INFORMATIONS DE PAIEMENT
    if data['paiement']['iban']:
        elements.append(Paragraph("<b>INFORMATIONS DE PAIEMENT</b>", style_bold))
        elements.append(Spacer(1, 3*mm))
        
        paiement_text = f"""
        <b>IBAN :</b> {data['paiement']['iban']}<br/>
        <b>BIC :</b> {data['paiement']['bic'] or 'N/A'}<br/>
        """
        
        if data['paiement']['reference_mandat']:
            paiement_text += f"<b>Référence mandat :</b> {data['paiement']['reference_mandat']}<br/>"
        
        elements.append(Paragraph(paiement_text, style_normal))
    
    # Construire le PDF
    doc.build(elements)
    
    logger.info(f"PDF généré : {output_path}")
    return output_path


def _format_date_display(date_str: str) -> str:
    """Formate une date YYYYMMDD en DD/MM/YYYY."""
    if not date_str or len(date_str) != 8:
        return date_str
    
    return f"{date_str[6:8]}/{date_str[4:6]}/{date_str[0:4]}"


def _build_party_info(party: Dict) -> Paragraph:
    """Construit le paragraphe d'informations d'une partie."""
    style = ParagraphStyle(
        'PartyInfo',
        fontSize=9,
        leading=12,
        textColor=colors.HexColor('#333333')
    )
    
    adresse = party['adresse']
    
    info = f"""
    <b>{party['nom']}</b><br/>
    {adresse['ligne1']}<br/>
    """
    
    if adresse['ligne2']:
        info += f"{adresse['ligne2']}<br/>"
    
    info += f"{adresse['code_postal']} {adresse['ville']}<br/>"
    info += f"{adresse['pays']}<br/>"
    
    if party['siren']:
        info += f"<br/><b>SIREN :</b> {party['siren']}<br/>"
    
    if party['tva_intra']:
        info += f"<b>TVA :</b> {party['tva_intra']}<br/>"
    
    if party['email']:
        info += f"<b>Email :</b> {party['email']}"
    
    return Paragraph(info, style)