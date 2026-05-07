from airflow import DAG
from airflow.providers.postgres.hooks.postgres import PostgresHook
from datetime import datetime, timedelta
from airflow.providers.standard.operators.python import PythonOperator
import logging
import json
import os
import sys

# Initialiser le logger
logger = logging.getLogger(__name__)

# ✅ Configuration à mettre ICI (avant le DAG)
DEFAULT_ARGS = {
    'owner': 'prefiloc',
    'depends_on_past': False,
    'email_on_failure': False,
    'email_on_retry': False,
  
}


def extract_facture_data(**context):
    """Task 1: Extraction des données facture depuis PostgreSQL."""
    sys.path.insert(0, '/usr/local/airflow')
    from include.hooks.postgres_pivot_hook import PostgresPivotHook
    
    # Récupérer l'ID de la facture (passé en paramètre ou config)
    id_facture = context['dag_run'].conf.get('id_facture', 5) if context['dag_run'].conf else 5
    
    logger.info(f"Extraction facture ID {id_facture}")
    
    hook = PostgresPivotHook()
    data = hook.get_facture_complete(id_facture)
    
    if not data:
        raise ValueError(f"Facture {id_facture} introuvable")
    
    # Afficher les données extraites
    logger.info(f"=== FACTURE EXTRAITE ===")
    logger.info(f"Numéro: {data['facture']['numero']}")
    logger.info(f"Vendeur: {data['vendeur']['nom_legal']}")
    logger.info(f"Acheteur: {data['acheteur']['nom_legal']}")
    logger.info(f"Montant TTC: {data['facture']['total_ttc']} €")
    logger.info(f"Nombre de lignes: {len(data['lignes'])}")
    
    # Pousser vers XCom
    context['task_instance'].xcom_push(key='facture_data', value=data)
    context['task_instance'].xcom_push(key='id_facture', value=id_facture)
    
    logger.info(f"✅ Extraction réussie : facture {data['facture']['numero']}")
    return data['facture']['numero']


def validate_data(**context):
    """Task 2: Validation cohérence des données."""
    sys.path.insert(0, '/usr/local/airflow')
    from include.utils.validators import validate_data_coherence
    
    data = context['task_instance'].xcom_pull(key='facture_data', task_ids='extract_facture_data')
    id_facture = context['task_instance'].xcom_pull(key='id_facture', task_ids='extract_facture_data')
    
    logger.info("Validation des données")
    
    valid, errors = validate_data_coherence(data)
    
    if not valid:
        logger.error(f"Erreurs de validation: {errors}")
        raise ValueError(f"Données invalides: {', '.join(errors)}")
    
    logger.info("✅ Données valides")
    return True


# Définition du DAG
with DAG(
    dag_id='generate_facturx',
    default_args=DEFAULT_ARGS,  # ✅ CORRECTION ICI
    description='Génération Factur-X depuis pivot PostgreSQL',
    schedule=None,
    start_date=datetime(2026, 5, 1),
    catchup=False,
    tags=['facturx', 'prefiloc', 'rfe']
) as dag:
    
    task_extract = PythonOperator(
        task_id='extract_facture_data',
        python_callable=extract_facture_data
    )
    
    task_validate = PythonOperator(
        task_id='validate_data',
        python_callable=validate_data
    )
    
    # Dépendance : extraction puis validation
    task_extract >> task_validate