"""
Générateur de XML CrossIndustryInvoice (CII) conforme EN 16931.
Norme européenne pour la facturation électronique.
"""
from typing import Dict
from xml.etree.ElementTree import Element, SubElement, tostring, register_namespace
from xml.dom import minidom
import logging

logger = logging.getLogger(__name__)


def build_xml_cii(data: Dict) -> str:
    """
    Construit un XML CrossIndustryInvoice conforme EN 16931.
    
    Args:
        data: Dictionnaire normalisé par facturx_mapper
        
    Returns:
        str: XML formaté
    """
    
    # Namespaces obligatoires EN 16931
    namespaces = {
        'rsm': 'urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100',
        'ram': 'urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100',
        'qdt': 'urn:un:unece:uncefact:data:standard:QualifiedDataType:100',
        'udt': 'urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100'
    }
    
    # Enregistrer les namespaces (compatible Python 3.13)
    for prefix, uri in namespaces.items():
        register_namespace(prefix, uri)
    
    # Racine du document
    root = Element(f"{{{namespaces['rsm']}}}CrossIndustryInvoice")
    
    # Contexte d'échange (obligatoire)
    exchange_context = SubElement(root, f"{{{namespaces['rsm']}}}ExchangedDocumentContext")
    
    # Profil du document (obligatoire)
    guideline = SubElement(exchange_context, f"{{{namespaces['ram']}}}GuidelineSpecifiedDocumentContextParameter")
    guideline_id = SubElement(guideline, f"{{{namespaces['ram']}}}ID")
    guideline_id.text = "urn:cen.eu:en16931:2017"
    
    # Document échangé (obligatoire)
    exchanged_document = SubElement(root, f"{{{namespaces['rsm']}}}ExchangedDocument")
    
    # Numéro de facture (obligatoire)
    doc_id = SubElement(exchanged_document, f"{{{namespaces['ram']}}}ID")
    doc_id.text = data['facture']['numero']
    
    # Type de document (obligatoire)
    doc_type = SubElement(exchanged_document, f"{{{namespaces['ram']}}}TypeCode")
    doc_type.text = data['facture']['type_code']
    
    # Date d'émission (obligatoire)
    issue_datetime = SubElement(exchanged_document, f"{{{namespaces['ram']}}}IssueDateTime")
    datetime_string = SubElement(issue_datetime, f"{{{namespaces['udt']}}}DateTimeString")
    datetime_string.set('format', '102')
    datetime_string.text = data['facture']['date_emission']
    
    # Transaction commerciale (obligatoire)
    supply_chain = SubElement(root, f"{{{namespaces['rsm']}}}SupplyChainTradeTransaction")
    
    # Lignes de facture (obligatoire)
    for ligne in data['lignes']:
        _add_ligne_item(supply_chain, ligne, namespaces)
    
    # Accord commercial (obligatoire)
    trade_agreement = SubElement(supply_chain, f"{{{namespaces['ram']}}}ApplicableHeaderTradeAgreement")
    
    # Référence acheteur
    if data['facture']['reference_acheteur']:
        buyer_ref = SubElement(trade_agreement, f"{{{namespaces['ram']}}}BuyerReference")
        buyer_ref.text = data['facture']['reference_acheteur']
    
    # Vendeur (obligatoire)
    _add_seller_party(trade_agreement, data['vendeur'], namespaces)
    
    # Acheteur (obligatoire)
    _add_buyer_party(trade_agreement, data['acheteur'], namespaces)
    
    # Livraison (obligatoire avec au moins un élément enfant)
    trade_delivery = SubElement(supply_chain, f"{{{namespaces['ram']}}}ApplicableHeaderTradeDelivery")
    # Ajouter un événement de livraison (requis pour PEPPOL-EN16931-R008)
    delivery_event = SubElement(trade_delivery, f"{{{namespaces['ram']}}}ActualDeliverySupplyChainEvent")
    occurrence_datetime = SubElement(delivery_event, f"{{{namespaces['ram']}}}OccurrenceDateTime")
    delivery_datetime_string = SubElement(occurrence_datetime, f"{{{namespaces['udt']}}}DateTimeString")
    delivery_datetime_string.set('format', '102')
    delivery_datetime_string.text = data['facture']['date_emission']  # Utiliser date facture comme date de livraison
    
    # Règlement (obligatoire)
    trade_settlement = SubElement(supply_chain, f"{{{namespaces['ram']}}}ApplicableHeaderTradeSettlement")
    
    # Devise (obligatoire)
    currency = SubElement(trade_settlement, f"{{{namespaces['ram']}}}InvoiceCurrencyCode")
    currency.text = data['facture']['devise']
    
    # Moyen de paiement
    if data['paiement']['code']:
        _add_payment_means(trade_settlement, data['paiement'], namespaces)
    
    # TVA par taux (obligatoire)
    for tva in data['tva']:
        _add_tax_breakdown(trade_settlement, tva, namespaces)
    
    # Date d'échéance
    if data['facture']['date_echeance']:
        _add_payment_terms(trade_settlement, data['facture']['date_echeance'], namespaces)
    
    # Totaux monétaires (obligatoire)
    _add_monetary_summation(trade_settlement, data['totaux'], namespaces)
    
    # Convertir en string XML formaté
    xml_string = tostring(root, encoding='unicode')
    
    # Formatter avec minidom pour rendre lisible
    dom = minidom.parseString(xml_string)
    pretty_xml = dom.toprettyxml(indent="  ", encoding='UTF-8').decode('utf-8')
    
    # Enlever la ligne vide après la déclaration XML
    lines = pretty_xml.split('\n')
    pretty_xml = '\n'.join([line for line in lines if line.strip()])
    
    return pretty_xml


def _add_ligne_item(parent: Element, ligne: Dict, ns: Dict):
    """Ajoute une ligne de facture."""
    item = SubElement(parent, f"{{{ns['ram']}}}IncludedSupplyChainTradeLineItem")
    
    # Numéro de ligne
    line_doc = SubElement(item, f"{{{ns['ram']}}}AssociatedDocumentLineDocument")
    line_id = SubElement(line_doc, f"{{{ns['ram']}}}LineID")
    line_id.text = str(ligne['numero'])
    
    # Produit/Service
    product = SubElement(item, f"{{{ns['ram']}}}SpecifiedTradeProduct")
    product_name = SubElement(product, f"{{{ns['ram']}}}Name")
    product_name.text = ligne['nom']
    
    if ligne['description']:
        product_desc = SubElement(product, f"{{{ns['ram']}}}Description")
        product_desc.text = ligne['description']
    
    # Accord de ligne
    line_agreement = SubElement(item, f"{{{ns['ram']}}}SpecifiedLineTradeAgreement")
    
    # Prix unitaire net
    net_price = SubElement(line_agreement, f"{{{ns['ram']}}}NetPriceProductTradePrice")
    charge_amount = SubElement(net_price, f"{{{ns['ram']}}}ChargeAmount")
    charge_amount.text = ligne['prix_unitaire']
    
    # Livraison de ligne
    line_delivery = SubElement(item, f"{{{ns['ram']}}}SpecifiedLineTradeDelivery")
    
    # Quantité livrée
    billed_quantity = SubElement(line_delivery, f"{{{ns['ram']}}}BilledQuantity")
    billed_quantity.set('unitCode', ligne['unite'])
    billed_quantity.text = ligne['quantite']
    
    # Règlement de ligne
    line_settlement = SubElement(item, f"{{{ns['ram']}}}SpecifiedLineTradeSettlement")
    
    # TVA applicable
    tax_category = SubElement(line_settlement, f"{{{ns['ram']}}}ApplicableTradeTax")
    tax_type = SubElement(tax_category, f"{{{ns['ram']}}}TypeCode")
    tax_type.text = "VAT"
    
    tax_category_code = SubElement(tax_category, f"{{{ns['ram']}}}CategoryCode")
    tax_category_code.text = ligne['code_tva']
    
    tax_percent = SubElement(tax_category, f"{{{ns['ram']}}}RateApplicablePercent")
    tax_percent.text = ligne['taux_tva']
    
    # Montant net de la ligne
    summation = SubElement(line_settlement, f"{{{ns['ram']}}}SpecifiedTradeSettlementLineMonetarySummation")
    line_total = SubElement(summation, f"{{{ns['ram']}}}LineTotalAmount")
    line_total.text = ligne['montant_net']


def _add_seller_party(parent: Element, vendeur: Dict, ns: Dict):
    """Ajoute les informations du vendeur."""
    seller = SubElement(parent, f"{{{ns['ram']}}}SellerTradeParty")
    
    # Nom
    name = SubElement(seller, f"{{{ns['ram']}}}Name")
    name.text = vendeur['nom']
    
    # Identifiant légal (SIREN)
    if vendeur['siren']:
        legal_org = SubElement(seller, f"{{{ns['ram']}}}SpecifiedLegalOrganization")
        legal_id = SubElement(legal_org, f"{{{ns['ram']}}}ID")
        legal_id.set('schemeID', '0009')  # 0009 = SIREN
        legal_id.text = vendeur['siren']
    
    # Adresse postale
    _add_postal_address(seller, vendeur['adresse'], ns)
    
    # Email
    if vendeur['email']:
        email_comm = SubElement(seller, f"{{{ns['ram']}}}URIUniversalCommunication")
        email_uri = SubElement(email_comm, f"{{{ns['ram']}}}URIID")
        email_uri.set('schemeID', 'EM')
        email_uri.text = vendeur['email']
    
    # TVA
    if vendeur['tva_intra']:
        tax_reg = SubElement(seller, f"{{{ns['ram']}}}SpecifiedTaxRegistration")
        tax_id = SubElement(tax_reg, f"{{{ns['ram']}}}ID")
        tax_id.set('schemeID', 'VA')
        tax_id.text = vendeur['tva_intra']


def _add_buyer_party(parent: Element, acheteur: Dict, ns: Dict):
    """Ajoute les informations de l'acheteur."""
    buyer = SubElement(parent, f"{{{ns['ram']}}}BuyerTradeParty")
    
    # Nom
    name = SubElement(buyer, f"{{{ns['ram']}}}Name")
    name.text = acheteur['nom']
    
    # Identifiant légal (SIREN)
    if acheteur['siren']:
        legal_org = SubElement(buyer, f"{{{ns['ram']}}}SpecifiedLegalOrganization")
        legal_id = SubElement(legal_org, f"{{{ns['ram']}}}ID")
        legal_id.set('schemeID', '0009')
        legal_id.text = acheteur['siren']
    
    # Adresse postale
    _add_postal_address(buyer, acheteur['adresse'], ns)
    
    # Email
    if acheteur['email']:
        email_comm = SubElement(buyer, f"{{{ns['ram']}}}URIUniversalCommunication")
        email_uri = SubElement(email_comm, f"{{{ns['ram']}}}URIID")
        email_uri.set('schemeID', 'EM')
        email_uri.text = acheteur['email']
    
    # TVA
    if acheteur['tva_intra']:
        tax_reg = SubElement(buyer, f"{{{ns['ram']}}}SpecifiedTaxRegistration")
        tax_id = SubElement(tax_reg, f"{{{ns['ram']}}}ID")
        tax_id.set('schemeID', 'VA')
        tax_id.text = acheteur['tva_intra']


def _add_postal_address(parent: Element, adresse: Dict, ns: Dict):
    """Ajoute une adresse postale."""
    postal_address = SubElement(parent, f"{{{ns['ram']}}}PostalTradeAddress")
    
    if adresse['code_postal']:
        postcode = SubElement(postal_address, f"{{{ns['ram']}}}PostcodeCode")
        postcode.text = adresse['code_postal']
    
    if adresse['ligne1']:
        line1 = SubElement(postal_address, f"{{{ns['ram']}}}LineOne")
        line1.text = adresse['ligne1']
    
    if adresse['ligne2']:
        line2 = SubElement(postal_address, f"{{{ns['ram']}}}LineTwo")
        line2.text = adresse['ligne2']
    
    if adresse['ville']:
        city = SubElement(postal_address, f"{{{ns['ram']}}}CityName")
        city.text = adresse['ville']
    
    if adresse['pays']:
        country = SubElement(postal_address, f"{{{ns['ram']}}}CountryID")
        country.text = adresse['pays']


def _add_payment_means(parent: Element, paiement: Dict, ns: Dict):
    """Ajoute les moyens de paiement."""
    payment_means = SubElement(parent, f"{{{ns['ram']}}}SpecifiedTradeSettlementPaymentMeans")
    
    # Code moyen de paiement
    type_code = SubElement(payment_means, f"{{{ns['ram']}}}TypeCode")
    type_code.text = paiement['code']
    
    # Informations bancaires (SEPA)
    if paiement['iban']:
        creditor_account = SubElement(payment_means, f"{{{ns['ram']}}}PayeePartyCreditorFinancialAccount")
        iban = SubElement(creditor_account, f"{{{ns['ram']}}}IBANID")
        iban.text = paiement['iban']
        
        if paiement['bic']:
            institution = SubElement(creditor_account, f"{{{ns['ram']}}}AccountName")
            institution.text = paiement['bic']


def _add_tax_breakdown(parent: Element, tva: Dict, ns: Dict):
    """Ajoute une ventilation de TVA - EN 16931 COMPLIANT."""
    tax = SubElement(parent, f"{{{ns['ram']}}}ApplicableTradeTax")
    
    # Montant TVA calculé
    tax_amount = SubElement(tax, f"{{{ns['ram']}}}CalculatedAmount")
    tax_amount.text = tva['montant']
    
    # Type de taxe
    type_code = SubElement(tax, f"{{{ns['ram']}}}TypeCode")
    type_code.text = "VAT"
    
    # IMPORTANT : BasisAmount DOIT venir AVANT CategoryCode
    basis_amount = SubElement(tax, f"{{{ns['ram']}}}BasisAmount")
    basis_amount.text = tva['base']
    
    # Catégorie
    category_code = SubElement(tax, f"{{{ns['ram']}}}CategoryCode")
    category_code.text = tva['categorie']
    
    # Taux
    percent = SubElement(tax, f"{{{ns['ram']}}}RateApplicablePercent")
    percent.text = tva['taux']


def _add_payment_terms(parent: Element, date_echeance: str, ns: Dict):
    """Ajoute les conditions de paiement."""
    payment_terms = SubElement(parent, f"{{{ns['ram']}}}SpecifiedTradePaymentTerms")
    
    due_date = SubElement(payment_terms, f"{{{ns['ram']}}}DueDateDateTime")
    datetime_string = SubElement(due_date, f"{{{ns['udt']}}}DateTimeString")
    datetime_string.set('format', '102')
    datetime_string.text = date_echeance


def _add_monetary_summation(parent: Element, totaux: Dict, ns: Dict):
    """Ajoute les totaux monétaires."""
    summation = SubElement(parent, f"{{{ns['ram']}}}SpecifiedTradeSettlementHeaderMonetarySummation")
    
    # Total lignes HT
    line_total = SubElement(summation, f"{{{ns['ram']}}}LineTotalAmount")
    line_total.text = totaux['lignes_ht']
    
    # Base imposable
    tax_basis = SubElement(summation, f"{{{ns['ram']}}}TaxBasisTotalAmount")
    tax_basis.text = totaux['total_ht']
    
    # Total TVA
    tax_total = SubElement(summation, f"{{{ns['ram']}}}TaxTotalAmount")
    tax_total.set('currencyID', 'EUR')
    tax_total.text = totaux['total_tva']
    
    # Total TTC
    grand_total = SubElement(summation, f"{{{ns['ram']}}}GrandTotalAmount")
    grand_total.text = totaux['total_ttc']
    
    # Net à payer
    due_payable = SubElement(summation, f"{{{ns['ram']}}}DuePayableAmount")
    due_payable.text = totaux['net_a_payer']