"""
Validations XSD et business rules pour Factur-X.
"""
from typing import Dict, List, Tuple
import logging

logger = logging.getLogger(__name__)


def validate_data_coherence(data: Dict) -> Tuple[bool, List[str]]:
    """
    Valide la cohérence des données avant génération.
    
    Args:
        data: Données brutes PostgreSQL
        
    Returns:
        (bool, List[str]): (valide, liste d'erreurs)
    """
    errors = []
    facture = data['facture']
    lignes = data['lignes']
    tva_par_taux = data['tva_par_taux']
    
    # Vérifier que les totaux correspondent
    if lignes:
        total_lignes = sum(float(l['montant_net_ligne']) for l in lignes)
        if abs(total_lignes - float(facture['total_ht'])) > 0.01:
            errors.append(f"Total lignes ({total_lignes:.2f}) != total HT ({facture['total_ht']:.2f})")
    
    # Vérifier TVA
    if tva_par_taux:
        total_tva_calcule = sum(float(t['montant_tva']) for t in tva_par_taux)
        if abs(total_tva_calcule - float(facture['total_tva'])) > 0.01:
            errors.append(f"Total TVA calculé ({total_tva_calcule:.2f}) != total TVA ({facture['total_tva']:.2f})")
    
    # Vérifier vendeur/acheteur
    if not data['vendeur']:
        errors.append("Vendeur manquant")
    if not data['acheteur']:
        errors.append("Acheteur manquant")
    
    # Vérifier lignes
    if not lignes:
        errors.append("Aucune ligne de facture")
    
    return (len(errors) == 0, errors)


def validate_xml_structure(xml_string: str) -> Tuple[bool, List[str]]:
    """
    Valide la structure XML (bien formé).
    
    Args:
        xml_string: XML à valider
        
    Returns:
        (bool, List[str]): (valide, liste d'erreurs)
    """
    try:
        from lxml import etree
        etree.fromstring(xml_string.encode('utf-8'))
        return (True, [])
    except Exception as e:
        return (False, [str(e)])


def validate_facturx(pdf_path: str) -> Tuple[bool, List[str]]:
    """
    Valide un Factur-X généré (basique).
    
    Args:
        pdf_path: Chemin du PDF Factur-X
        
    Returns:
        (bool, List[str]): (valide, liste d'erreurs/warnings)
    """
    warnings = []
    
    try:
        from facturx import get_facturx_xml_from_pdf
        
        with open(pdf_path, 'rb') as f:
            xml_filename, xml_content = get_facturx_xml_from_pdf(f.read())
        
        if not xml_content:
            return (False, ["XML non trouvé dans le PDF"])
        
        # Vérifier que le XML est bien formé
        valid_xml, xml_errors = validate_xml_structure(xml_content.decode('utf-8'))
        if not valid_xml:
            return (False, xml_errors)
        
        return (True, warnings)
        
    except Exception as e:
        logger.error(f"Erreur validation Factur-X: {e}")
        return (False, [str(e)])