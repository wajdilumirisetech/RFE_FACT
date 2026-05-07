"""
Mapping des données pivot vers le modèle Factur-X.
"""
from typing import Dict, List
from datetime import date, datetime


def format_date_cii(d: date) -> str:
    """Formate une date au format CII (YYYYMMDD)."""
    if isinstance(d, str):
        d = datetime.fromisoformat(d).date()
    return d.strftime('%Y%m%d')


def format_decimal(value: float, decimales: int = 2) -> str:
    """Formate un nombre décimal pour XML."""
    return f"{value:.{decimales}f}"


def map_facture_to_facturx(data: Dict) -> Dict:
    """
    Transforme les données pivot en structure Factur-X.
    
    Args:
        data: Données brutes depuis PostgreSQL
        
    Returns:
        Structure mappée pour génération XML/PDF
    """
    facture = data['facture']
    vendeur = data['vendeur']
    acheteur = data['acheteur']
    lignes = data['lignes']
    tva_par_taux = data['tva_par_taux']
    
    # Adresses
    adresse_vendeur = data['adresses_vendeur'][0] if data['adresses_vendeur'] else {}
    adresse_acheteur = data['adresses_acheteur'][0] if data['adresses_acheteur'] else {}
    
    # Moyen de paiement
    moyen_paiement = data['moyens_paiement'][0] if data['moyens_paiement'] else {}
    
    # Références
    references = {ref['type_reference']: ref['valeur'] for ref in data['references']}
    
    return {
        # En-tête facture
        'numero': facture['numero'],
        'type_code': facture['type_code'],
        'profil': facture['profil_facturx'],
        'date_emission': format_date_cii(facture['date_emission']),
        'date_echeance': format_date_cii(facture['date_echeance']) if facture.get('date_echeance') else None,
        'periode_debut': format_date_cii(facture['periode_debut']) if facture.get('periode_debut') else None,
        'periode_fin': format_date_cii(facture['periode_fin']) if facture.get('periode_fin') else None,
        'devise': facture['code_devise'],
        
        # Vendeur
        'vendeur': {
            'nom': vendeur['nom_legal'],
            'siren': vendeur['siren'],
            'siret': vendeur['siret'],
            'tva_intra': vendeur['numero_tva_intra'],
            'email': vendeur.get('email'),
            'adresse': {
                'ligne1': adresse_vendeur.get('ligne_1'),
                'ligne2': adresse_vendeur.get('ligne_2'),
                'code_postal': adresse_vendeur.get('code_postal'),
                'ville': adresse_vendeur.get('ville'),
                'pays': adresse_vendeur.get('code_pays')
            }
        },
        
        # Acheteur
        'acheteur': {
            'nom': acheteur['nom_legal'],
            'siren': acheteur['siren'],
            'siret': acheteur['siret'],
            'tva_intra': acheteur['numero_tva_intra'],
            'email': acheteur.get('email'),
            'adresse': {
                'ligne1': adresse_acheteur.get('ligne_1'),
                'ligne2': adresse_acheteur.get('ligne_2'),
                'code_postal': adresse_acheteur.get('code_postal'),
                'ville': adresse_acheteur.get('ville'),
                'pays': adresse_acheteur.get('code_pays')
            }
        },
        
        # Lignes
        'lignes': [
            {
                'numero': ligne['numero_ligne'],
                'code_article': ligne['code_article_vendeur'],
                'nom': ligne['nom_article'],
                'description': ligne.get('description'),
                'quantite': float(ligne['quantite']),
                'unite': ligne['unite_mesure'],
                'prix_unitaire': float(ligne['prix_unitaire_net']),
                'code_tva': ligne['code_tva'],
                'taux_tva': float(ligne['taux_tva']),
                'montant_ht': float(ligne['montant_net_ligne'])
            }
            for ligne in lignes
        ],
        
        # TVA
        'tva': [
            {
                'code': tva['code_tva'],
                'taux': float(tva['taux_tva']),
                'base': float(tva['base_imposable']),
                'montant': float(tva['montant_tva'])
            }
            for tva in tva_par_taux
        ],
        
        # Totaux
        'totaux': {
            'ht': float(facture['total_ht']),
            'tva': float(facture['total_tva']),
            'ttc': float(facture['total_ttc']),
            'a_payer': float(facture['net_a_payer'])
        },
        
        # Paiement
        'paiement': {
            'code_moyen': moyen_paiement.get('code_moyen'),
            'iban': moyen_paiement.get('iban'),
            'bic': moyen_paiement.get('bic'),
            'mandat': moyen_paiement.get('reference_mandat'),
            'conditions': moyen_paiement.get('conditions_paiement')
        },
        
        # Références
        'references': {
            'contrat': references.get('CONTRAT'),
            'commande': references.get('BON_COMMANDE')
        }
    }