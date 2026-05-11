"""
Mapper pour transformer les données PostgreSQL en format Factur-X.
VERSION PROFESSIONNELLE : utilise les tables référentiels PostgreSQL.
"""
from typing import Dict, List, Optional
from datetime import datetime
from decimal import Decimal
import logging

logger = logging.getLogger(__name__)


def format_date_cii(date_value) -> str:
    """
    Formate une date au format CII (YYYYMMDD - format 102).
    
    Args:
        date_value: date Python ou string
        
    Returns:
        str: Date au format YYYYMMDD
    """
    if isinstance(date_value, str):
        try:
            date_obj = datetime.strptime(date_value, '%Y-%m-%d')
        except ValueError:
            try:
                date_obj = datetime.strptime(date_value, '%d/%m/%Y')
            except ValueError:
                return date_value.replace('-', '').replace('/', '')[:8]
    else:
        date_obj = date_value
    
    return date_obj.strftime('%Y%m%d')


def format_decimal(value, decimals=2) -> str:
    """
    Formate un nombre décimal pour le XML (point comme séparateur).
    
    Args:
        value: nombre à formater
        decimals: nombre de décimales (défaut: 2)
        
    Returns:
        str: Nombre formaté avec point
    """
    if value is None:
        return "0.00"
    
    if isinstance(value, str):
        value = float(value.replace(',', '.'))
    
    return f"{float(value):.{decimals}f}"


def format_siren(siren: str) -> str:
    """
    Nettoie et formate un SIREN (9 chiffres).
    
    Args:
        siren: SIREN brut
        
    Returns:
        str: SIREN nettoyé (9 chiffres)
    """
    if not siren:
        return ""
    
    cleaned = ''.join(c for c in str(siren) if c.isdigit())
    return cleaned[:9]


def format_tva_intra(tva: str) -> str:
    """
    Formate un numéro de TVA intracommunautaire.
    
    Args:
        tva: Numéro TVA brut
        
    Returns:
        str: TVA formaté (ex: FR12345678901)
    """
    if not tva:
        return ""
    
    cleaned = tva.replace(' ', '').upper()
    return cleaned


def get_code_tva_facturx(hook, code_tva: str) -> str:
    """
    Récupère le code TVA UN/ECE 5305 depuis le référentiel.
    
    Args:
        hook: PostgresHook
        code_tva: Code TVA interne
        
    Returns:
        str: Code UN/ECE 5305 (S, AA, Z, E, etc.)
    """
    query = """
    SELECT code_un_ece
    FROM pivot_facturx.ref_codes_tva
    WHERE code = %(code)s AND actif = TRUE
    """
    
    try:
        df = hook.get_pandas_df(query, parameters={'code': code_tva})
        if not df.empty:
            return df.to_dict('records')[0]['code_un_ece']
    except Exception as e:
        logger.warning(f"Erreur mapping code TVA {code_tva}: {e}")
    
    return 'S'  # Par défaut: taux standard


def get_unite_mesure_facturx(hook, unite: str) -> str:
    """
    Récupère le code unité UN/CEFACT Rec.20 depuis le référentiel.
    
    Args:
        hook: PostgresHook
        unite: Code unité
        
    Returns:
        str: Code UN/CEFACT Rec.20
    """
    query = """
    SELECT code
    FROM pivot_facturx.ref_unites_mesure
    WHERE code = %(code)s AND actif = TRUE
    """
    
    try:
        df = hook.get_pandas_df(query, parameters={'code': unite})
        if not df.empty:
            return df.to_dict('records')[0]['code']
    except Exception as e:
        logger.warning(f"Erreur mapping unité {unite}: {e}")
    
    return 'C62'  # Par défaut: unité (pièce)


def get_type_facture_facturx(hook, type_code: str) -> str:
    """
    Récupère le code type facture UN/ECE 1001 depuis le référentiel.
    
    Args:
        hook: PostgresHook
        type_code: Code type facture interne
        
    Returns:
        str: Code UN/ECE 1001
    """
    query = """
    SELECT code
    FROM pivot_facturx.ref_types_facture
    WHERE code = %(code)s AND actif = TRUE
    """
    
    try:
        df = hook.get_pandas_df(query, parameters={'code': type_code})
        if not df.empty:
            return df.to_dict('records')[0]['code']
    except Exception as e:
        logger.warning(f"Erreur mapping type facture {type_code}: {e}")
    
    return '380'  # Par défaut: facture commerciale


def get_moyen_paiement_facturx(hook, code_moyen: str) -> str:
    """
    Récupère le code moyen de paiement UN/ECE 4461 depuis le référentiel.
    
    Args:
        hook: PostgresHook
        code_moyen: Code moyen de paiement interne
        
    Returns:
        str: Code UN/ECE 4461
    """
    query = """
    SELECT code
    FROM pivot_facturx.ref_moyens_paiement
    WHERE code = %(code)s AND actif = TRUE
    """
    
    try:
        df = hook.get_pandas_df(query, parameters={'code': code_moyen})
        if not df.empty:
            return df.to_dict('records')[0]['code']
    except Exception as e:
        logger.warning(f"Erreur mapping moyen paiement {code_moyen}: {e}")
    
    return '30'  # Par défaut: virement


def map_facture_to_facturx(data: Dict, hook) -> Dict:
    """
    Transforme les données brutes PostgreSQL en structure normalisée Factur-X.
    VERSION PROFESSIONNELLE : utilise les référentiels PostgreSQL.
    
    Args:
        data: Dictionnaire avec facture, vendeur, acheteur, lignes, etc.
        hook: PostgresHook pour accéder aux référentiels
        
    Returns:
        Dict: Structure prête pour génération XML
    """
    facture = data['facture']
    vendeur = data['vendeur']
    acheteur = data['acheteur']
    lignes = data['lignes']
    tva_par_taux = data['tva_par_taux']
    moyens_paiement = data['moyens_paiement']
    adresses_vendeur = data['adresses_vendeur']
    adresses_acheteur = data['adresses_acheteur']
    
    # Trouver l'adresse principale du vendeur
    adresse_vendeur = next(
        (a for a in adresses_vendeur if a.get('type_adresse') == 'FACTURATION'), 
        adresses_vendeur[0] if adresses_vendeur else {}
    )
    
    # Trouver l'adresse principale de l'acheteur
    adresse_acheteur = next(
        (a for a in adresses_acheteur if a.get('type_adresse') == 'FACTURATION'), 
        adresses_acheteur[0] if adresses_acheteur else {}
    )
    
    # Moyen de paiement principal
    moyen_paiement = moyens_paiement[0] if moyens_paiement else {}
    
    # Mapper le type de facture via référentiel
    type_code = get_type_facture_facturx(hook, facture.get('type_code', '380'))
    
    # Mapper le moyen de paiement via référentiel
    code_paiement = get_moyen_paiement_facturx(hook, moyen_paiement.get('code_moyen', '30'))
    
    return {
        'facture': {
            'numero': facture['numero'],
            'type_code': type_code,
            'date_emission': format_date_cii(facture['date_emission']),
            'date_echeance': format_date_cii(facture.get('date_echeance')) if facture.get('date_echeance') else None,
            'devise': facture.get('code_devise', 'EUR'),
            'reference_acheteur': facture.get('reference_acheteur', ''),
            'reference_vendeur': facture.get('reference_vendeur', ''),
        },
        'vendeur': {
            'nom': vendeur['nom_legal'],
            'siren': format_siren(vendeur.get('siren', '')),
            'tva_intra': format_tva_intra(vendeur.get('numero_tva_intra', '')),
            'email': vendeur.get('email', ''),
            'adresse': {
                'ligne1': adresse_vendeur.get('ligne_1', ''),
                'ligne2': adresse_vendeur.get('ligne_2', ''),
                'code_postal': adresse_vendeur.get('code_postal', ''),
                'ville': adresse_vendeur.get('ville', ''),
                'pays': adresse_vendeur.get('code_pays', 'FR'),
            }
        },
        'acheteur': {
            'nom': acheteur['nom_legal'],
            'siren': format_siren(acheteur.get('siren', '')),
            'tva_intra': format_tva_intra(acheteur.get('numero_tva_intra', '')),
            'email': acheteur.get('email', ''),
            'adresse': {
                'ligne1': adresse_acheteur.get('ligne_1', ''),
                'ligne2': adresse_acheteur.get('ligne_2', ''),
                'code_postal': adresse_acheteur.get('code_postal', ''),
                'ville': adresse_acheteur.get('ville', ''),
                'pays': adresse_acheteur.get('code_pays', 'FR'),
            }
        },
        'lignes': [
            {
                'numero': idx + 1,
                'nom': ligne['nom_article'],
                'description': ligne.get('description', ''),
                'quantite': format_decimal(ligne['quantite'], 3),
                'unite': get_unite_mesure_facturx(hook, ligne.get('unite_mesure', 'C62')),
                'prix_unitaire': format_decimal(ligne['prix_unitaire_net']),
                'montant_net': format_decimal(ligne['montant_net_ligne']),
                'code_tva': get_code_tva_facturx(hook, ligne.get('code_tva', 'S')),
                'taux_tva': format_decimal(ligne['taux_tva']),
            }
            for idx, ligne in enumerate(lignes)
        ],
        'tva': [
            {
                'categorie': get_code_tva_facturx(hook, tva.get('code_tva', 'S')),
                'taux': format_decimal(tva['taux_tva']),
                'base': format_decimal(tva['base_imposable']),
                'montant': format_decimal(tva['montant_tva']),
            }
            for tva in tva_par_taux
        ],
        'totaux': {
            'lignes_ht': format_decimal(facture['total_lignes_ht']),
            'total_ht': format_decimal(facture['total_ht']),
            'total_tva': format_decimal(facture['total_tva']),
            'total_ttc': format_decimal(facture['total_ttc']),
            'net_a_payer': format_decimal(facture.get('net_a_payer', facture['total_ttc'])),
        },
        'paiement': {
            'code': code_paiement,
            'iban': moyen_paiement.get('iban', ''),
            'bic': moyen_paiement.get('bic', ''),
            'reference_mandat': moyen_paiement.get('reference_mandat', ''),
            'conditions': moyen_paiement.get('conditions_paiement', ''),
        }
    }