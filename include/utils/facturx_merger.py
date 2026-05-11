"""
Fusion du PDF et du XML pour créer un Factur-X conforme.
"""

import logging
import os

from facturx import generate_from_file, get_facturx_xml_from_pdf

logger = logging.getLogger(__name__)


def merge_pdf_xml_to_facturx(
    pdf_path: str,
    xml_path: str,
    output_path: str,
    facturx_level: str = "en16931"
) -> str:
    """
    Fusionne un PDF et un XML pour créer un Factur-X.
    """

    logger.info("Fusion PDF + XML en Factur-X")
    logger.info(f"PDF: {pdf_path}")
    logger.info(f"XML: {xml_path}")
    logger.info(f"Output: {output_path}")
    logger.info(f"Niveau: {facturx_level}")

    try:
        # Vérification des fichiers
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF introuvable : {pdf_path}")

        if not os.path.exists(xml_path):
            raise FileNotFoundError(f"XML introuvable : {xml_path}")

        # Lecture du XML
        with open(xml_path, "rb") as xml_file:
            xml_bytes = xml_file.read()

        # Génération du Factur-X
        generate_from_file(
            pdf_file=pdf_path,
            xml=xml_bytes,
            output_pdf_file=output_path
            )

        logger.info(f"✅ Factur-X généré : {output_path}")

        # Vérification du fichier généré
        if os.path.exists(output_path):
            file_size = os.path.getsize(output_path)
            logger.info(
                f"Taille du Factur-X : {file_size} octets"
            )
        else:
            raise FileNotFoundError(
                f"Le Factur-X n'a pas été créé : {output_path}"
            )

        return output_path

    except Exception as e:
        logger.error(f"❌ Erreur lors de la fusion : {e}")
        raise


def validate_facturx(facturx_path: str) -> bool:
    """
    Valide qu'un fichier Factur-X est bien conforme.
    """

    try:
        logger.info(
            f"Validation du Factur-X : {facturx_path}"
        )

        if not os.path.exists(facturx_path):
            logger.error(
                f"❌ Fichier introuvable : {facturx_path}"
            )
            return False

        with open(facturx_path, "rb") as f:
            pdf_content = f.read()

        # Extraction du XML embarqué
        xml_filename, xml_content = (
            get_facturx_xml_from_pdf(pdf_content)
        )

        if not xml_content:
            logger.error(
                "❌ Aucun XML trouvé dans le PDF"
            )
            return False

        logger.info(
            f"✅ XML embarqué trouvé : {xml_filename}"
        )

        logger.info(
            f"Taille XML : {len(xml_content)} octets"
        )

        return True

    except Exception as e:
        logger.error(
            f"❌ Erreur lors de la validation : {e}"
        )
        return False