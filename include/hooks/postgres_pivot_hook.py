"""
Hook PostgreSQL custom pour connexion au pivot Factur-X.
"""
from airflow.providers.postgres.hooks.postgres import PostgresHook
from typing import Dict, List, Optional
import logging
import pandas as pd

logger = logging.getLogger(__name__)

# =============================================================================
# REQUÊTES SQL
# =============================================================================

SCHEMA = "pivot_facturx"

GET_FACTURE_BY_ID = f"""
SELECT 
    f.id_facture, f.numero, f.type_code, rt.libelle AS type_libelle,
    rt.nature AS type_nature, f.profil_facturx, f.date_emission,
    f.date_echeance, f.periode_debut, f.periode_fin, f.code_devise,
    f.reference_acheteur, f.reference_vendeur, f.total_lignes_ht,
    f.total_ht, f.total_tva, f.total_ttc, f.net_a_payer, f.statut
FROM {SCHEMA}.factures f
LEFT JOIN {SCHEMA}.ref_types_facture rt ON f.type_code = rt.code
WHERE f.id_facture = %(id_facture)s
"""

GET_VENDEUR_FACTURE = f"""
SELECT t.id_tiers, t.siren, t.siret, t.numero_tva_intra, t.nom_legal, t.email
FROM {SCHEMA}.tiers t
JOIN {SCHEMA}.factures f ON f.id_vendeur = t.id_tiers
WHERE f.id_facture = %(id_facture)s
"""

GET_ACHETEUR_FACTURE = f"""
SELECT t.id_tiers, t.siren, t.siret, t.numero_tva_intra, t.nom_legal, t.email
FROM {SCHEMA}.tiers t
JOIN {SCHEMA}.factures f ON f.id_acheteur = t.id_tiers
WHERE f.id_facture = %(id_facture)s
"""

GET_ADRESSES_TIERS = f"""
SELECT a.ligne_1, a.ligne_2, a.code_postal, a.ville, a.code_pays, a.type_adresse
FROM {SCHEMA}.adresses a
WHERE a.id_tiers = %(id_tiers)s
ORDER BY a.principale DESC
"""

GET_LIGNES_FACTURE = f"""
SELECT lf.numero_ligne, lf.code_article_vendeur, lf.nom_article, lf.description,
       lf.quantite, lf.unite_mesure, lf.prix_unitaire_net, lf.code_tva,
       lf.taux_tva, lf.montant_net_ligne
FROM {SCHEMA}.lignes_facture lf
WHERE lf.id_facture = %(id_facture)s
ORDER BY lf.numero_ligne
"""

GET_TVA_PAR_TAUX_FACTURE = f"""
SELECT tva.code_tva, tva.taux_tva, tva.base_imposable, tva.montant_tva
FROM {SCHEMA}.tva_par_taux tva
WHERE tva.id_facture = %(id_facture)s
ORDER BY tva.taux_tva DESC
"""

GET_MOYENS_PAIEMENT_FACTURE = f"""
SELECT mp.code_moyen, mp.iban, mp.bic, mp.reference_mandat, mp.conditions_paiement
FROM {SCHEMA}.moyens_paiement_facture mp
WHERE mp.id_facture = %(id_facture)s
"""

GET_REFERENCES_DOCUMENTS_FACTURE = f"""
SELECT rd.type_reference, rd.valeur, rd.description
FROM {SCHEMA}.references_documents rd
WHERE rd.id_facture = %(id_facture)s
"""

GET_FACTURES_A_GENERER = f"""
SELECT f.id_facture, f.numero, f.date_emission, f.total_ttc, f.statut
FROM {SCHEMA}.factures f
WHERE f.statut = 'PRETE'
ORDER BY f.date_emission DESC
LIMIT 100
"""

UPDATE_STATUT_FACTURE = f"""
UPDATE {SCHEMA}.factures
SET statut = %(nouveau_statut)s, date_modification = CURRENT_TIMESTAMP,
    modifie_par = %(modifie_par)s
WHERE id_facture = %(id_facture)s
RETURNING id_facture, numero, statut
"""

UPDATE_CHEMIN_FACTURX = f"""
UPDATE {SCHEMA}.factures
SET chemin_pdf_facturx = %(chemin_pdf)s, date_modification = CURRENT_TIMESTAMP
WHERE id_facture = %(id_facture)s
"""

INSERT_LOG_TRANSFORMATION = f"""
INSERT INTO {SCHEMA}.sys_mapping_logs (
    source_systeme, source_id, id_facture, statut, message, detail
) VALUES (
    %(source_systeme)s, %(source_id)s, %(id_facture)s,
    %(statut)s, %(message)s, %(detail)s::jsonb
)
RETURNING id_log, horodatage
"""


class PostgresPivotHook(PostgresHook):
    """Hook custom pour interagir avec la base pivot_facturx."""
    
    def __init__(self, postgres_conn_id: str = 'postgres_rfe', **kwargs):
        super().__init__(postgres_conn_id=postgres_conn_id, **kwargs)
        self.schema = 'pivot_facturx'
    
    def get_facture_complete(self, id_facture: int) -> Optional[Dict]:
        """Récupère une facture complète avec tous ses composants."""
        try:
            # Facture
            df = self.get_pandas_df(GET_FACTURE_BY_ID, parameters={'id_facture': id_facture})
            if df.empty:
                logger.warning(f"Facture {id_facture} introuvable")
                return None
            facture = df.to_dict('records')[0]
            
            # Vendeur
            df = self.get_pandas_df(GET_VENDEUR_FACTURE, parameters={'id_facture': id_facture})
            vendeur = df.to_dict('records')[0] if not df.empty else None
            
            # Acheteur
            df = self.get_pandas_df(GET_ACHETEUR_FACTURE, parameters={'id_facture': id_facture})
            acheteur = df.to_dict('records')[0] if not df.empty else None
            
            # Adresses vendeur
            if vendeur:
                df = self.get_pandas_df(GET_ADRESSES_TIERS, parameters={'id_tiers': vendeur['id_tiers']})
                adresses_vendeur = df.to_dict('records')
            else:
                adresses_vendeur = []
            
            # Adresses acheteur
            if acheteur:
                df = self.get_pandas_df(GET_ADRESSES_TIERS, parameters={'id_tiers': acheteur['id_tiers']})
                adresses_acheteur = df.to_dict('records')
            else:
                adresses_acheteur = []
            
            # Lignes
            df = self.get_pandas_df(GET_LIGNES_FACTURE, parameters={'id_facture': id_facture})
            lignes = df.to_dict('records')
            
            # TVA
            df = self.get_pandas_df(GET_TVA_PAR_TAUX_FACTURE, parameters={'id_facture': id_facture})
            tva_par_taux = df.to_dict('records')
            
            # Moyens de paiement
            df = self.get_pandas_df(GET_MOYENS_PAIEMENT_FACTURE, parameters={'id_facture': id_facture})
            moyens_paiement = df.to_dict('records')
            
            # Références
            df = self.get_pandas_df(GET_REFERENCES_DOCUMENTS_FACTURE, parameters={'id_facture': id_facture})
            references = df.to_dict('records')
            
            return {
                'facture': facture, 
                'vendeur': vendeur, 
                'acheteur': acheteur,
                'adresses_vendeur': adresses_vendeur, 
                'adresses_acheteur': adresses_acheteur,
                'lignes': lignes, 
                'tva_par_taux': tva_par_taux,
                'moyens_paiement': moyens_paiement, 
                'references': references
            }
        except Exception as e:
            logger.error(f"Erreur extraction facture {id_facture}: {e}")
            raise
    
    def get_factures_a_generer(self) -> List[Dict]:
        """Récupère la liste des factures prêtes à générer."""
        return self.get_records(GET_FACTURES_A_GENERER)
    
    def update_statut_facture(self, id_facture: int, nouveau_statut: str, modifie_par: str = 'airflow') -> Dict:
        """Met à jour le statut d'une facture."""
        return self.get_first(UPDATE_STATUT_FACTURE, parameters={
            'id_facture': id_facture, 'nouveau_statut': nouveau_statut, 'modifie_par': modifie_par
        })
    
    def update_chemin_facturx(self, id_facture: int, chemin_pdf: str) -> None:
        """Enregistre le chemin du Factur-X généré."""
        self.run(UPDATE_CHEMIN_FACTURX, parameters={'id_facture': id_facture, 'chemin_pdf': chemin_pdf})
    
    def log_transformation(self, id_facture: int, statut: str, message: str, detail: Dict = None) -> None:
        """Enregistre un log de transformation."""
        import json
        self.run(INSERT_LOG_TRANSFORMATION, parameters={
            'source_systeme': 'AIRFLOW', 'source_id': f'dag_facturx_{id_facture}',
            'id_facture': id_facture, 'statut': statut, 'message': message,
            'detail': json.dumps(detail) if detail else '{}'
        })