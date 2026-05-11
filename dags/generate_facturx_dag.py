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

def generate_xml(**context):
    """Task 3: Génération du XML CrossIndustryInvoice."""
    sys.path.insert(0, '/usr/local/airflow')
    
    # Import des modules
    from include.hooks.postgres_pivot_hook import PostgresPivotHook
    import importlib.util
    
    # Charger facturx_mapper
    spec_mapper = importlib.util.spec_from_file_location(
        "facturx_mapper",
        "/usr/local/airflow/include/utils/facturx_mapper.py"
    )
    facturx_mapper = importlib.util.module_from_spec(spec_mapper)
    spec_mapper.loader.exec_module(facturx_mapper)
    
    # Charger xml_builder
    spec_builder = importlib.util.spec_from_file_location(
        "xml_builder",
        "/usr/local/airflow/include/utils/xml_builder.py"
    )
    xml_builder = importlib.util.module_from_spec(spec_builder)
    spec_builder.loader.exec_module(xml_builder)
    
    # Récupérer les données de la tâche 1
    data = context['task_instance'].xcom_pull(key='facture_data', task_ids='extract_facture_data')
    id_facture = context['task_instance'].xcom_pull(key='id_facture', task_ids='extract_facture_data')
    
    logger.info(f"Génération XML pour facture {id_facture}")
    
    # Créer le hook pour accéder aux référentiels
    hook = PostgresPivotHook()
    
    # Mapper les données vers le format Factur-X
    logger.info("Mapping des données vers format Factur-X")
    facturx_data = facturx_mapper.map_facture_to_facturx(data, hook)
    
    # Générer le XML
    logger.info("Construction du XML CrossIndustryInvoice")
    xml_content = xml_builder.build_xml_cii(facturx_data)
    
    # Sauvegarder le XML dans le dossier output
    import os
    output_dir = '/usr/local/airflow/output/xml'
    os.makedirs(output_dir, exist_ok=True)
    
    xml_path = f"{output_dir}/facture_{id_facture}.xml"
    with open(xml_path, 'w', encoding='utf-8') as f:
        f.write(xml_content)
    
    logger.info(f"✅ XML généré : {xml_path}")
    logger.info(f"Taille : {len(xml_content)} caractères")
    
    # Pousser le chemin vers XCom pour la tâche suivante
    context['task_instance'].xcom_push(key='xml_path', value=xml_path)
    context['task_instance'].xcom_push(key='xml_content', value=xml_content)
    context['task_instance'].xcom_push(key='facturx_data', value=facturx_data)
    
    return xml_path

def generate_pdf(**context):
    """Task 4: Génération du PDF visuel."""
    sys.path.insert(0, '/usr/local/airflow')
    
    import importlib.util
    
    # Charger pdf_builder
    spec_builder = importlib.util.spec_from_file_location(
        "pdf_builder",
        "/usr/local/airflow/include/utils/pdf_builder.py"
    )
    pdf_builder = importlib.util.module_from_spec(spec_builder)
    spec_builder.loader.exec_module(pdf_builder)
    
    # Récupérer les données mappées de la tâche 3
    facturx_data = context['task_instance'].xcom_pull(key='facturx_data', task_ids='generate_xml')
    id_facture = context['task_instance'].xcom_pull(key='id_facture', task_ids='extract_facture_data')
    
    logger.info(f"Génération PDF pour facture {id_facture}")
    
    # Créer le dossier output
    import os
    output_dir = '/usr/local/airflow/output/pdf'
    os.makedirs(output_dir, exist_ok=True)
    
    # Générer le PDF
    pdf_path = f"{output_dir}/facture_{id_facture}.pdf"
    logger.info(f"Construction du PDF : {pdf_path}")
    
    pdf_builder.build_pdf(facturx_data, pdf_path)
    
    # Vérifier que le fichier existe
    if os.path.exists(pdf_path):
        file_size = os.path.getsize(pdf_path)
        logger.info(f"✅ PDF généré : {pdf_path}")
        logger.info(f"Taille : {file_size} octets")
    else:
        raise FileNotFoundError(f"Le PDF n'a pas été créé : {pdf_path}")
    
    # Pousser vers XCom
    context['task_instance'].xcom_push(key='pdf_path', value=pdf_path)
    
    return pdf_path

def merge_facturx(**context):
    """Task 5: Fusion PDF + XML en Factur-X."""
    sys.path.insert(0, '/usr/local/airflow')
    
    import importlib.util
    
    # Charger facturx_merger
    spec_merger = importlib.util.spec_from_file_location(
        "facturx_merger",
        "/usr/local/airflow/include/utils/facturx_merger.py"
    )
    facturx_merger = importlib.util.module_from_spec(spec_merger)
    spec_merger.loader.exec_module(facturx_merger)
    
    # Récupérer les chemins
    pdf_path = context['task_instance'].xcom_pull(key='pdf_path', task_ids='generate_pdf')
    xml_path = context['task_instance'].xcom_pull(key='xml_path', task_ids='generate_xml')
    id_facture = context['task_instance'].xcom_pull(key='id_facture', task_ids='extract_facture_data')
    
    logger.info(f"Fusion Factur-X pour facture {id_facture}")
    
    # Créer le dossier output
    import os
    output_dir = '/usr/local/airflow/output/facturx'
    os.makedirs(output_dir, exist_ok=True)
    
    # Générer le Factur-X
    facturx_path = f"{output_dir}/facture_{id_facture}_facturx.pdf"
    
    facturx_merger.merge_pdf_xml_to_facturx(
        pdf_path=pdf_path,
        xml_path=xml_path,
        output_path=facturx_path,
        facturx_level='en16931'
    )
    
    # Valider le Factur-X
    logger.info("Validation du Factur-X généré")
    is_valid = facturx_merger.validate_facturx(facturx_path)
    
    if not is_valid:
        raise ValueError("Le Factur-X généré n'est pas valide !")
    
    logger.info("✅✅✅ FACTUR-X VALIDE ET CONFORME EN 16931 ✅✅✅")
    
    # Pousser vers XCom
    context['task_instance'].xcom_push(key='facturx_path', value=facturx_path)
    
    return facturx_path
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
    task_generate_xml = PythonOperator(
        task_id='generate_xml',
        python_callable=generate_xml
    )

    task_generate_pdf = PythonOperator(
        task_id='generate_pdf',
        python_callable=generate_pdf
    )


task_merge_facturx = PythonOperator(
        task_id='merge_facturx',
        python_callable=merge_facturx
    )    # Dépendance : extraction puis validation
# Dépendances : extraction → validation → génération XML
  # Dépendances
task_extract >> task_validate >> task_generate_xml >> task_generate_pdf >> task_merge_facturx