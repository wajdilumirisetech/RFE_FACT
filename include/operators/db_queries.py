"""
Requêtes SQL pour extraction des factures depuis le pivot PostgreSQL.

Toutes les requêtes utilisent le schema pivot_facturx explicitement.
"""

# Schema par défaut
SCHEMA = "pivot_facturx"

# =============================================================================
# REQUÊTE PRINCIPALE : FACTURE COMPLÈTE
# =============================================================================

GET_FACTURE_BY_ID = f"""
SELECT 
    f.id_facture,
    f.numero,
    f.type_code,
    rt.libelle AS type_libelle,
    rt.nature AS type_nature,
    f.profil_facturx,
    f.date_emission,
    f.date_echeance,
    f.periode_debut,
    f.periode_fin,
    f.code_devise,
    f.reference_acheteur,
    f.reference_vendeur,
    f.total_lignes_ht,
    f.total_ht,
    f.total_tva,
    f.total_ttc,
    f.net_a_payer,
    f.statut
FROM {SCHEMA}.factures f
LEFT JOIN {SCHEMA}.ref_types_facture rt ON f.type_code = rt.code
WHERE f.id_facture = %(id_facture)s
"""

GET_VENDEUR_FACTURE = f"""
SELECT 
    t.id_tiers,
    t.siren,
    t.siret,
    t.numero_tva_intra,
    t.nom_legal,
    t.email
FROM {SCHEMA}.tiers t
JOIN {SCHEMA}.factures f ON f.id_vendeur = t.id_tiers
WHERE f.id_facture = %(id_facture)s
"""

GET_ACHETEUR_FACTURE = f"""
SELECT 
    t.id_tiers,
    t.siren,
    t.siret,
    t.numero_tva_intra,
    t.nom_legal,
    t.email
FROM {SCHEMA}.tiers t
JOIN {SCHEMA}.factures f ON f.id_acheteur = t.id_tiers
WHERE f.id_facture = %(id_facture)s
"""

GET_ADRESSES_TIERS = f"""
SELECT 
    a.ligne_1,
    a.ligne_2,
    a.code_postal,
    a.ville,
    a.code_pays,
    a.type_adresse
FROM {SCHEMA}.adresses a
WHERE a.id_tiers = %(id_tiers)s
ORDER BY a.principale DESC
"""

GET_LIGNES_FACTURE = f"""
SELECT 
    lf.numero_ligne,
    lf.code_article_vendeur,
    lf.nom_article,
    lf.description,
    lf.quantite,
    lf.unite_mesure,
    lf.prix_unitaire_net,
    lf.code_tva,
    lf.taux_tva,
    lf.montant_net_ligne
FROM {SCHEMA}.lignes_facture lf
WHERE lf.id_facture = %(id_facture)s
ORDER BY lf.numero_ligne
"""

GET_TVA_PAR_TAUX_FACTURE = f"""
SELECT 
    tva.code_tva,
    tva.taux_tva,
    tva.base_imposable,
    tva.montant_tva
FROM {SCHEMA}.tva_par_taux tva
WHERE tva.id_facture = %(id_facture)s
ORDER BY tva.taux_tva DESC
"""

GET_MOYENS_PAIEMENT_FACTURE = f"""
SELECT 
    mp.code_moyen,
    mp.iban,
    mp.bic,
    mp.reference_mandat,
    mp.conditions_paiement
FROM {SCHEMA}.moyens_paiement_facture mp
WHERE mp.id_facture = %(id_facture)s
"""

GET_REFERENCES_DOCUMENTS_FACTURE = f"""
SELECT 
    rd.type_reference,
    rd.valeur,
    rd.description
FROM {SCHEMA}.references_documents rd
WHERE rd.id_facture = %(id_facture)s
"""

# =============================================================================
# REQUÊTES DE LISTE
# =============================================================================

GET_FACTURES_A_GENERER = f"""
SELECT 
    f.id_facture,
    f.numero,
    f.date_emission,
    f.total_ttc,
    f.statut
FROM {SCHEMA}.factures f
WHERE f.statut = 'PRETE'
ORDER BY f.date_emission DESC
LIMIT 100
"""

# =============================================================================
# MISE À JOUR
# =============================================================================

UPDATE_STATUT_FACTURE = f"""
UPDATE {SCHEMA}.factures
SET 
    statut = %(nouveau_statut)s,
    date_modification = CURRENT_TIMESTAMP,
    modifie_par = %(modifie_par)s
WHERE id_facture = %(id_facture)s
RETURNING id_facture, numero, statut
"""

UPDATE_CHEMIN_FACTURX = f"""
UPDATE {SCHEMA}.factures
SET 
    chemin_pdf_facturx = %(chemin_pdf)s,
    date_modification = CURRENT_TIMESTAMP
WHERE id_facture = %(id_facture)s
"""

# =============================================================================
# LOGGING
# =============================================================================

INSERT_LOG_TRANSFORMATION = f"""
INSERT INTO {SCHEMA}.sys_mapping_logs (
    source_systeme,
    source_id,
    id_facture,
    statut,
    message,
    detail
) VALUES (
    %(source_systeme)s,
    %(source_id)s,
    %(id_facture)s,
    %(statut)s,
    %(message)s,
    %(detail)s::jsonb
)
RETURNING id_log, horodatage
"""
