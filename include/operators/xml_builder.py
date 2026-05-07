"""
Construction du XML CII (Cross Industry Invoice) conforme EN 16931.
"""
from lxml import etree
from typing import Dict


def build_xml_cii(data: Dict) -> str:
    """
    Construit le XML CII à partir des données mappées.
    
    Args:
        data: Données Factur-X mappées
        
    Returns:
        XML CII sous forme de string
    """
    # Namespaces
    NS = {
        'rsm': 'urn:un:unece:uncefact:data:standard:CrossIndustryInvoice:100',
        'ram': 'urn:un:unece:uncefact:data:standard:ReusableAggregateBusinessInformationEntity:100',
        'qdt': 'urn:un:unece:uncefact:data:standard:QualifiedDataType:100',
        'udt': 'urn:un:unece:uncefact:data:standard:UnqualifiedDataType:100'
    }
    
    # Création de l'élément racine
    root = etree.Element(
        f"{{{NS['rsm']}}}CrossIndustryInvoice",
        nsmap=NS
    )
    
    # Context
    context = etree.SubElement(root, f"{{{NS['rsm']}}}ExchangedDocumentContext")
    guideline = etree.SubElement(context, f"{{{NS['ram']}}}GuidelineSpecifiedDocumentContextParameter")
    etree.SubElement(guideline, f"{{{NS['ram']}}}ID").text = "urn:cen.eu:en16931:2017"
    
    # Document
    doc = etree.SubElement(root, f"{{{NS['rsm']}}}ExchangedDocument")
    etree.SubElement(doc, f"{{{NS['ram']}}}ID").text = data['numero']
    etree.SubElement(doc, f"{{{NS['ram']}}}TypeCode").text = data['type_code']
    
    issue_date = etree.SubElement(doc, f"{{{NS['ram']}}}IssueDateTime")
    etree.SubElement(issue_date, f"{{{NS['udt']}}}DateTimeString", format="102").text = data['date_emission']
    
    # Transaction
    transaction = etree.SubElement(root, f"{{{NS['rsm']}}}SupplyChainTradeTransaction")
    
    # Lignes
    for ligne in data['lignes']:
        line_item = etree.SubElement(transaction, f"{{{NS['ram']}}}IncludedSupplyChainTradeLineItem")
        
        # Numéro ligne
        line_doc = etree.SubElement(line_item, f"{{{NS['ram']}}}AssociatedDocumentLineDocument")
        etree.SubElement(line_doc, f"{{{NS['ram']}}}LineID").text = str(ligne['numero'])
        
        # Produit
        product = etree.SubElement(line_item, f"{{{NS['ram']}}}SpecifiedTradeProduct")
        if ligne['code_article']:
            etree.SubElement(product, f"{{{NS['ram']}}}SellerAssignedID").text = ligne['code_article']
        etree.SubElement(product, f"{{{NS['ram']}}}Name").text = ligne['nom']
        
        # Prix
        agreement = etree.SubElement(line_item, f"{{{NS['ram']}}}SpecifiedLineTradeAgreement")
        net_price = etree.SubElement(agreement, f"{{{NS['ram']}}}NetPriceProductTradePrice")
        etree.SubElement(net_price, f"{{{NS['ram']}}}ChargeAmount").text = f"{ligne['prix_unitaire']:.2f}"
        
        # Quantité
        delivery = etree.SubElement(line_item, f"{{{NS['ram']}}}SpecifiedLineTradeDelivery")
        etree.SubElement(delivery, f"{{{NS['ram']}}}BilledQuantity", unitCode=ligne['unite']).text = f"{ligne['quantite']:.2f}"
        
        # Montant
        settlement = etree.SubElement(line_item, f"{{{NS['ram']}}}SpecifiedLineTradeSettlement")
        
        tax = etree.SubElement(settlement, f"{{{NS['ram']}}}ApplicableTradeTax")
        etree.SubElement(tax, f"{{{NS['ram']}}}TypeCode").text = "VAT"
        etree.SubElement(tax, f"{{{NS['ram']}}}CategoryCode").text = ligne['code_tva']
        etree.SubElement(tax, f"{{{NS['ram']}}}RateApplicablePercent").text = f"{ligne['taux_tva']:.2f}"
        
        summation = etree.SubElement(settlement, f"{{{NS['ram']}}}SpecifiedTradeSettlementLineMonetarySummation")
        etree.SubElement(summation, f"{{{NS['ram']}}}LineTotalAmount").text = f"{ligne['montant_ht']:.2f}"
    
    # Agreement (vendeur + acheteur)
    agreement = etree.SubElement(transaction, f"{{{NS['ram']}}}ApplicableHeaderTradeAgreement")
    
    # Vendeur
    seller = etree.SubElement(agreement, f"{{{NS['ram']}}}SellerTradeParty")
    etree.SubElement(seller, f"{{{NS['ram']}}}Name").text = data['vendeur']['nom']
    
    seller_legal = etree.SubElement(seller, f"{{{NS['ram']}}}SpecifiedLegalOrganization")
    etree.SubElement(seller_legal, f"{{{NS['ram']}}}ID", schemeID="0002").text = data['vendeur']['siren']
    
    seller_address = etree.SubElement(seller, f"{{{NS['ram']}}}PostalTradeAddress")
    etree.SubElement(seller_address, f"{{{NS['ram']}}}PostcodeCode").text = data['vendeur']['adresse']['code_postal']
    etree.SubElement(seller_address, f"{{{NS['ram']}}}LineOne").text = data['vendeur']['adresse']['ligne1']
    etree.SubElement(seller_address, f"{{{NS['ram']}}}CityName").text = data['vendeur']['adresse']['ville']
    etree.SubElement(seller_address, f"{{{NS['ram']}}}CountryID").text = data['vendeur']['adresse']['pays']
    
    seller_tax = etree.SubElement(seller, f"{{{NS['ram']}}}SpecifiedTaxRegistration")
    etree.SubElement(seller_tax, f"{{{NS['ram']}}}ID", schemeID="VA").text = data['vendeur']['tva_intra']
    
    # Acheteur
    buyer = etree.SubElement(agreement, f"{{{NS['ram']}}}BuyerTradeParty")
    etree.SubElement(buyer, f"{{{NS['ram']}}}Name").text = data['acheteur']['nom']
    
    buyer_legal = etree.SubElement(buyer, f"{{{NS['ram']}}}SpecifiedLegalOrganization")
    etree.SubElement(buyer_legal, f"{{{NS['ram']}}}ID", schemeID="0002").text = data['acheteur']['siren']
    
    buyer_address = etree.SubElement(buyer, f"{{{NS['ram']}}}PostalTradeAddress")
    etree.SubElement(buyer_address, f"{{{NS['ram']}}}PostcodeCode").text = data['acheteur']['adresse']['code_postal']
    etree.SubElement(buyer_address, f"{{{NS['ram']}}}LineOne").text = data['acheteur']['adresse']['ligne1']
    etree.SubElement(buyer_address, f"{{{NS['ram']}}}CityName").text = data['acheteur']['adresse']['ville']
    etree.SubElement(buyer_address, f"{{{NS['ram']}}}CountryID").text = data['acheteur']['adresse']['pays']
    
    buyer_tax = etree.SubElement(buyer, f"{{{NS['ram']}}}SpecifiedTaxRegistration")
    etree.SubElement(buyer_tax, f"{{{NS['ram']}}}ID", schemeID="VA").text = data['acheteur']['tva_intra']
    
    # Settlement (totaux + TVA)
    settlement = etree.SubElement(transaction, f"{{{NS['ram']}}}ApplicableHeaderTradeSettlement")
    etree.SubElement(settlement, f"{{{NS['ram']}}}InvoiceCurrencyCode").text = data['devise']
    
    # TVA par taux
    for tva in data['tva']:
        tax_elem = etree.SubElement(settlement, f"{{{NS['ram']}}}ApplicableTradeTax")
        etree.SubElement(tax_elem, f"{{{NS['ram']}}}CalculatedAmount").text = f"{tva['montant']:.2f}"
        etree.SubElement(tax_elem, f"{{{NS['ram']}}}TypeCode").text = "VAT"
        etree.SubElement(tax_elem, f"{{{NS['ram']}}}BasisAmount").text = f"{tva['base']:.2f}"
        etree.SubElement(tax_elem, f"{{{NS['ram']}}}CategoryCode").text = tva['code']
        etree.SubElement(tax_elem, f"{{{NS['ram']}}}RateApplicablePercent").text = f"{tva['taux']:.2f}"
    
    # Totaux
    monetary = etree.SubElement(settlement, f"{{{NS['ram']}}}SpecifiedTradeSettlementHeaderMonetarySummation")
    etree.SubElement(monetary, f"{{{NS['ram']}}}TaxBasisTotalAmount").text = f"{data['totaux']['ht']:.2f}"
    etree.SubElement(monetary, f"{{{NS['ram']}}}TaxTotalAmount", currencyID=data['devise']).text = f"{data['totaux']['tva']:.2f}"
    etree.SubElement(monetary, f"{{{NS['ram']}}}GrandTotalAmount").text = f"{data['totaux']['ttc']:.2f}"
    etree.SubElement(monetary, f"{{{NS['ram']}}}DuePayableAmount").text = f"{data['totaux']['a_payer']:.2f}"
    
    # Retourner le XML sous forme de string
    return etree.tostring(
        root,
        pretty_print=True,
        xml_declaration=True,
        encoding='UTF-8'
    ).decode('utf-8')