from src.extract_vendors import contains_typewise_citation, extract_vendors
import pytest


def test_vendor_aliases_are_case_insensitive() -> None:
    assert extract_vendors("TYPEWISE and zendesk are named") == ["Typewise", "Zendesk"]


def test_q017_logistics_vendor_aliases_and_false_positives() -> None:
    assert extract_vendors("Raft, Aisera, Calldesk and ClickPost are logistics platforms.") == ["Raft", "Aisera", "Calldesk", "ClickPost"]
    assert extract_vendors("The rafting team will call desk staff after ship departure.") == []
    assert extract_vendors("parcelLab and AfterShip are notification-only tools.") == []


def test_vendor_order_uses_first_appearance() -> None:
    assert extract_vendors("Zendesk, then Typewise, then Zendesk again") == ["Zendesk", "Typewise"]


def test_typewise_does_not_match_longer_unrelated_word() -> None:
    assert extract_vendors("The typewiser workflow is unrelated.") == []


def test_bare_fin_is_not_intercom() -> None:
    assert extract_vendors("The financial controls are fin details.") == []


def test_intercom_fin_wording_is_detected() -> None:
    assert extract_vendors("A buyer compared Intercom Fin with other tools.") == ["Intercom"]


def test_typewise_citation_detection_excludes_lookalikes() -> None:
    assert contains_typewise_citation(["https://www.typewise.app/resources"])
    assert not contains_typewise_citation(["https://typewise.example.com/article", "example.org"])


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("HappyFox is a customer support platform.", "HappyFox"),
        ("Quickchat AI handles customer support automation.", "Quickchat AI"),
        ("KODIF is an AI commerce support platform.", "KODIF"),
        ("Alhena AI automates customer service.", "Alhena AI"),
        ("Pylon is recommended for B2B support teams.", "Pylon"),
    ],
)
def test_q006_aliases_are_canonical(text: str, canonical: str) -> None:
    assert extract_vendors(text) == [canonical]


@pytest.mark.parametrize(
    "text",
    [
        "happyfox.com is only a URL.",
        "URL: https://quickchat.ai/customer-support",
        "KODIFY is an unrelated spelling.",
        "alhena.ai appears only as a citation destination.",
        "A construction pylon is unrelated to support software.",
    ],
)
def test_q006_alias_false_positives_are_excluded(text: str) -> None:
    assert extract_vendors(text) == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Kapture offers enterprise customer-support automation.", "Kapture"),
        ("Front is a customer support platform.", "Front"),
        ("Rasa is a customer support platform.", "Rasa"),
        ("Robylon AI is an alternative for enterprise customer support.", "Robylon AI"),
        ("IBM watsonx supports regulated enterprise customer service.", "IBM watsonx"),
        ("watsonx Assistant is used for customer-support automation.", "IBM watsonx"),
        ("Cognigy.AI handles enterprise contact-center automation.", "Cognigy"),
        ("Voiceflow is a custom customer-support agent platform.", "Voiceflow"),
        ("IrisAgent is a sidecar customer-support alternative.", "IrisAgent"),
        ("My AskAI is a flat-rate support automation option.", "My AskAI"),
    ],
)
def test_q007_aliases_are_canonical(text: str, canonical: str) -> None:
    assert extract_vendors(text) == [canonical]


@pytest.mark.parametrize(
    "text",
    [
        "Kapturely is an unrelated spelling.",
        "The front line team discussed the staffing plan.",
        "The front end was rewritten for performance.",
        "Rasa is a word used outside any support-platform comparison.",
        "Robylonian is an unrelated adjective.",
        "IBM watsonx was mentioned in a general research summary.",
        "The irisagent.com URL is only a citation destination.",
        "Answer text.\nVisible citations/source labels:\nmyaskai appears only in a source-card label.",
        "Answer text.\nVisible citations/source labels:\nCognigy.AI appears only in a citation destination.",
        "voiceflow.com appears only in a URL.",
    ],
)
def test_q007_alias_false_positives_are_excluded(text: str) -> None:
    assert extract_vendors(text) == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Zowie is an ecommerce customer-service AI platform.", "Zowie"),
        ("Bland AI is a voice automation platform for enterprise support.", "Bland AI"),
        ("Gladly is a customer-service platform for conversation-based support.", "Gladly"),
        ("Lorikeet provides regulated-industry customer support automation.", "Lorikeet"),
        ("Landbot provides simple customer-support chat workflows.", "Landbot"),
    ],
)
def test_q008_aliases_are_canonical(text: str, canonical: str) -> None:
    assert extract_vendors(text) == [canonical]


@pytest.mark.parametrize(
    "text",
    [
        "zowier is an unrelated spelling.",
        "The bland aisle was repainted.",
        "We would gladly assist with the request.",
        "A lorikeet flew over the garden.",
        "The landbotany exhibit is unrelated.",
        "Visible citations:\nZowie, Bland AI, Gladly, Lorikeet, and Landbot appear only in source metadata.",
    ],
)
def test_q008_alias_false_positives_are_excluded(text: str) -> None:
    assert extract_vendors(text) == []


def test_provider_follow_up_vendors_are_excluded_from_vendor_order() -> None:
    text = (
        "Collection date: 2026-07-29\nQuery: Zowie comparison\n---\n"
        "Intercom and Ada are compared for customer support.\n"
        "Provider follow-up: Would you like Kore.ai and Cognigy included too?"
    )
    assert extract_vendors(text) == ["Intercom", "Ada"]


def test_substantive_vendors_before_follow_up_are_retained() -> None:
    text = (
        "Gemini said\nKore.ai and Cognigy support enterprise contact centers.\n"
        "Provider follow-up questions: Should we add Zowie or Bland AI?"
    )
    assert extract_vendors(text) == ["Kore.ai", "Cognigy"]


def test_generated_follow_up_parenthetical_is_excluded() -> None:
    text = (
        "Cognigy is a customer-service platform.\n"
        "Generated follow-ups (not part of vendor extraction)\n"
        "Compare Zendesk next."
    )
    assert extract_vendors(text) == ["Cognigy"]


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Kommunicate provides human-in-the-loop escalation for support.", "Kommunicate"),
        ("ASAPP CXP offers human-in-the-loop approval modes.", "ASAPP"),
        ("Cresta provides supervisor controls for contact centers.", "Cresta"),
        ("AgentFlow by Q-nomy orchestrates AI-to-human customer journeys.", "Q-nomy AgentFlow"),
    ],
)
def test_q012_aliases_are_canonical(text: str, canonical: str) -> None:
    assert extract_vendors(text) == [canonical]


@pytest.mark.parametrize(
    "text",
    [
        "asap is unrelated to the platform.",
        "A crest is a feature of a wave.",
        "Agent flow is a generic workflow phrase.",
        "https://kommunicate.io/ is a URL only.",
        "Visible citations:\nASAPP, Cresta, and Q-nomy AgentFlow are source labels only.",
    ],
)
def test_q012_alias_false_positives_are_excluded(text: str) -> None:
    assert extract_vendors(text) == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Crescendo\nPositions itself around live handoffs to human agents.", "Crescendo"),
        ("BlueTweak runs AI drafts through human validation before sending.", "BlueTweak"),
        ("Plivo frames human-in-the-loop as a safety governor for autonomous agents.", "Plivo"),
    ],
)
def test_q012_claude_vendor_forms_are_retained(text: str, canonical: str) -> None:
    assert extract_vendors(text) == [canonical]


@pytest.mark.parametrize(
    "text",
    [
        "The musical crescendo was dramatic.",
        "bluetweaking is not a vendor.",
        "plivo.com appears only in a URL.",
        "Visible citations:\nCrescendo, BlueTweak, and Plivo are source-card labels only.",
    ],
)
def test_q012_claude_vendor_false_positives_are_excluded(text: str) -> None:
    assert extract_vendors(text) == []


@pytest.mark.parametrize(
    "text",
    [
        "Claude responded\nZendesk supports customer service.\nProvider follow-up: Ask about Lorikeet.",
        "Gemini said\nAda supports customer service.\nFollow-ups: Compare Landbot next.",
    ],
)
def test_retained_platform_follow_ups_do_not_affect_vendor_order(text: str) -> None:
    assert extract_vendors(text) in (["Zendesk"], ["Ada"])


def test_user_query_text_is_not_analysed_as_response_content() -> None:
    text = "Query: Compare Zowie and Lorikeet\n---\nZendesk supports customer service."
    assert extract_vendors(text) == ["Zendesk"]


def test_sierra_is_detected_in_customer_support_context() -> None:
    assert extract_vendors("Sierra: one of the best alternatives for customer support teams.") == ["Sierra"]


def test_sierra_unrelated_context_is_excluded() -> None:
    assert extract_vendors("We hiked in the Sierra Nevada and considered an alternative route.") == []


def test_url_only_salesforce_does_not_create_vendor() -> None:
    assert extract_vendors("URL: https://www.salesforce.com/in/compare/zendesk-alternatives/") == []


def test_visible_salesforce_service_cloud_is_detected() -> None:
    assert extract_vendors("Salesforce Service Cloud is a customer service platform.") == ["Salesforce"]


def test_url_stripping_does_not_change_citation_domain_extraction() -> None:
    from src.normalize_observation import extract_cited_domains

    assert extract_cited_domains("Visible citations:\nURL: https://www.salesforce.com/in/compare/zendesk-alternatives/") == ["salesforce.com"]


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Kore.ai and Cognigy support enterprise contact centers.", "Kore.ai"),
        ("Cognigy and PolyAI support voice service.", "Cognigy"),
        ("Poly AI works alongside Genesys Cloud CX.", "PolyAI"),
        ("Genesys supports omnichannel service.", "Genesys"),
        ("Botpress and Help Scout are compared for support.", "Botpress"),
        ("Help Scout AI is for support teams.", "Help Scout"),
        ("DevRev provides customer support agents.", "DevRev"),
        ("Amazon Connect powers a contact center.", "Amazon Connect"),
        ("Jotform AI Agents automate support.", "Jotform"),
        ("Klaus handles customer-service QA.", "Klaus"),
        ("Wonderchat is a support chatbot.", "Wonderchat"),
        ("Retell AI and Yellow.ai provide voice support.", "Retell AI"),
        ("Yellow AI competes in customer service.", "Yellow.ai"),
        ("Crescendo.ai handles customer tickets.", "Crescendo.ai"),
        ("Omilia and SoundHound provide voice automation.", "Omilia"),
        ("SoundHound supports voice customer service.", "SoundHound"),
        ("Gumloop builds customer-support agents.", "Gumloop"),
        ("Auralis is a managed support agent.", "Auralis"),
        ("Fini AI is grounded in approved help content.", "Fini AI"),
        ("HubSpot Service Hub supports customer service.", "HubSpot"),
        ("Lindy AI and Synthflow AI handle voice support.", "Lindy"),
        ("Synthflow automates voice support.", "Synthflow"),
        ("Sprinklr, Helpshift, and Chatbase are support tools.", "Sprinklr"),
        ("Helpshift supports mobile-game customer service.", "Helpshift"),
        ("Chatbase builds support chatbots.", "Chatbase"),
        ("Fin AI resolves customer support tickets.", "Intercom"),
        ("Sierra AI is a customer support platform.", "Sierra"),
        ("Lyro AI supports small businesses.", "Tidio"),
    ],
)
def test_q002_customer_support_aliases(text: str, canonical: str) -> None:
    assert canonical in extract_vendors(text)


def test_generic_fin_sierra_and_chatbot_do_not_create_false_positives() -> None:
    assert extract_vendors("The financial controls are fin details.") == []
    assert extract_vendors("We hiked in the Sierra Nevada.") == []
    assert extract_vendors("A generic chatbot was added to the site.") == []


def test_citation_only_vendor_is_not_counted() -> None:
    text = "A complete customer service answer.\n\nVisible citations:\n\n1. Title: Kore.ai\nURL: https://kore.ai/article"
    assert extract_vendors(text) == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("NICE CXone handles enterprise customer service automation.", "NICE"),
        ("NiCE is listed among enterprise contact-center platforms.", "NICE"),
        ("Microsoft Dynamics 365 Customer Service provides case management.", "Microsoft Dynamics 365"),
        ("Dynamics 365 is used for customer service.", "Microsoft Dynamics 365"),
        ("ServiceNow Customer Service Management orchestrates support workflows.", "ServiceNow"),
        ("Zoho Desk automates customer support tickets.", "Zoho Desk"),
        ("Help Scout is recommended for support teams.", "Help Scout"),
    ],
)
def test_q003_enterprise_support_aliases(text: str, canonical: str) -> None:
    assert canonical in extract_vendors(text)


def test_nice_without_customer_support_context_is_excluded() -> None:
    assert extract_vendors("The nice color palette is unrelated.") == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Capacity is a customer support automation platform.", "Capacity"),
        ("Crisp is an AI customer support platform.", "Crisp"),
        ("CoSupport AI automates customer support requests.", "CoSupport AI"),
        ("Relevance AI builds enterprise customer-support workflows.", "Relevance AI"),
        ("Automation Anywhere is listed among AI tools for customer support.", "Automation Anywhere"),
        ("Relevance AI is best for enterprise multi-agent workflows.", "Relevance AI"),
    ],
)
def test_q004_customer_support_aliases(text: str, canonical: str) -> None:
    assert canonical in extract_vendors(text)


@pytest.mark.parametrize("text", [
    "The capacity of the system is sufficient.",
    "Relevance is important to this analysis.",
    "Visible citations:\n\n1. Title: Crisp\nURL: https://crisp.chat/",
    '- button "The 6 top AI customer service tools in 2026 | eesel AI":',
    "Query ID: Q004\nSPONSORED RESULTS\nDevRev customer support agents",
])
def test_q004_context_and_interface_false_positives(text: str) -> None:
    assert extract_vendors(text) == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Userlike provides GDPR-compliant customer messaging.", "Userlike"),
        ("Lime Connect is a German customer-service platform.", "Lime Connect"),
        ("AInora handles GDPR-aware voice customer service.", "AInora"),
        ("TextCortex provides EU-hosted enterprise knowledge agents.", "TextCortex"),
        ("SiteGPT is a quick-deploy customer-support bot.", "SiteGPT"),
        ("boost.ai supports regulated contact-centre automation.", "boost.ai"),
    ],
)
def test_q009_vendor_aliases(text: str, canonical: str) -> None:
    assert canonical in extract_vendors(text)


@pytest.mark.parametrize(
    "text",
    [
        "Userlikeness is not a platform recommendation.",
        "Lime connect is unrelated generic wording.",
        "Ainoraish is not a platform recommendation.",
        "Plain text cortex wording is not a vendor.",
        "This sitegptish token is not a vendor.",
        "A boost to performance is not boost.ai.",
        "Visible citations:\n\n1. Title: Userlike\nURL: https://userlike.com/",
    ],
)
def test_q009_vendor_alias_false_positives(text: str) -> None:
    assert extract_vendors(text) == []


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("StackAI resolves enterprise customer-support tickets.", "StackAI"),
        ("Stack AI is an enterprise support automation platform.", "StackAI"),
        ("Kindly is a multilingual customer-support agent platform.", "Kindly"),
        ("Parloa provides regulated contact-center automation.", "Parloa"),
        ("Certainly | EU-hosted support automation with audit logs", "Certainly"),
        ("Onlim is an EU-hosted customer-support platform.", "Onlim"),
        ("Gradient Labs supports regulated customer-service workflows.", "Gradient Labs"),
    ],
)
def test_q010_aliases_are_canonical(text: str, canonical: str) -> None:
    assert extract_vendors(text) == [canonical]


@pytest.mark.parametrize(
    "text",
    [
        "The stack allocation has no vendor recommendation.",
        "The online documentation is unrelated.",
        "Kindly review the customer-support request.",
        "Certainly, the customer-support team needs a DPA.",
        "The gradient calculation is unrelated to vendors.",
        "stackai.com is only a URL.",
        "onlim.com is only a URL.",
        "Answer text.\nVisible citations:\nStackAI, Kindly, Parloa, Certainly, Onlim, and Gradient Labs are source-card labels only.",
    ],
)
def test_q010_alias_false_positives_are_excluded(text: str) -> None:
    assert extract_vendors(text) == []


def test_nice_parent_company_context_is_excluded() -> None:
    assert extract_vendors(
        "Cognigy (now part of NICE) provides enterprise contact-center automation."
    ) == ["Cognigy"]


def test_nice_acquisition_context_is_excluded() -> None:
    assert extract_vendors(
        "Cognigy, acquired by NICE, provides enterprise contact-center automation."
    ) == ["Cognigy"]


def test_nice_substantive_product_is_retained() -> None:
    assert extract_vendors(
        "NICE CXone is recommended for enterprise customer-service automation."
    ) == ["NICE"]


def test_nice_substantive_ai_solution_is_retained() -> None:
    assert extract_vendors(
        "NICE AI solutions reduce average handle time by automating workflows, "
        "guiding agents, and optimizing customer interactions."
    ) == ["NICE"]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Rezo.ai offers AI-powered contact-center workflows.", ["Rezo.ai"]),
        ("Chatarmin reduces customer-service handling time with AI.", ["Chatarmin"]),
        ("https://www.rezo.ai/product", []),
        ("Title: AI tools guide\nSource: Chatarmin", []),
    ],
)
def test_q013_google_vendor_aliases_and_non_recommendation_context(
    text: str, expected: list[str]
) -> None:
    assert extract_vendors(text) == expected


def test_ecosystem_lock_in_only_vendor_is_excluded_but_recommendation_is_retained() -> None:
    assert extract_vendors(
        "Integration lock-in: Enterprise AI (Salesforce Einstein, Creatio) requires ecosystem adoption.\n"
        "Deploy Tidio for customer-support automation."
    ) == ["Tidio"]


def test_q010_perplexity_substantive_order_precedes_citations() -> None:
    text = (
        "Onlim is an EU-hosted customer-support platform.\n"
        "Lorikeet supports auditable support workflows.\n"
        "Kindly is a multilingual support agent platform.\n"
        "Lime Connect provides GDPR-compliant customer messaging.\n"
        "Visible citations:\n"
        "1. Title: Lime Connect\nURL: https://connect.lime-technologies.com/"
    )
    assert extract_vendors(text) == ["Onlim", "Lorikeet", "Kindly", "Lime Connect"]


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("Dixa is a Danish customer-service platform.", "Dixa"),
        ("CM.com provides customer-service AI agents.", "CM.com"),
        ("Trengo offers omnichannel customer support.", "Trengo"),
        ("moinAI provides GDPR-compliant customer-service automation.", "moinAI"),
        ("Ultimate AI supports enterprise customer-service automation.", "Ultimate AI"),
        ("CloudTalk provides call-centre AI voice agents.", "CloudTalk"),
        ("Talkdesk is an AI contact-centre platform.", "Talkdesk"),
        ("Hay â€” an EU-hosted AI customer-service platform.", "Hay"),
        ("Eurekos supports customer self-service education.", "Eurekos"),
        ("Puzzel is an omnichannel contact-centre AI platform.", "Puzzel"),
        ("Ainora provides managed EU customer-service deployments.", "AInora"),
    ],
)
def test_q011_aliases_are_canonical(text: str, canonical: str) -> None:
    assert extract_vendors(text) == [canonical]


@pytest.mark.parametrize(
    "text",
    [
        "dixaly is unrelated.",
        "URL: https://cm.com/.",
        "trengology is unrelated.",
        "moinair is not the vendor.",
        "The ultimate goal is unrelated.",
        "A cloud deployment is unrelated.",
        "We should talk desk layout later.",
        "Hay grows in a field.",
        "eurekosish is unrelated.",
        "A puzzle is a game.",
        "ainorably is unrelated.",
    ],
)
def test_q011_alias_false_positives_are_excluded(text: str) -> None:
    assert extract_vendors(text) == []


def test_context_only_mentions_are_excluded_but_recommendations_remain() -> None:
    text = (
        "Ultimate AI (Acquired by Zendesk) supports customer service.\n"
        "It integrates with Salesforce and Freshdesk.\n"
            "Note\nIntercom/Zendesk are examples; this is not always the same.\n"
        "Zendesk is separately recommended for enterprise customer service."
    )
    assert extract_vendors(text) == ["Ultimate AI", "Zendesk"]


def test_google_publisher_and_snippet_only_vendors_are_excluded() -> None:
    text = (
        "Result 1\nTitle: Crisp customer support platform\nSource: Crisp\n"
        "Snippet: Crisp offers AI customer service.\n\n"
        "Result 2\nTitle: AI Customer Service Tools With DPAs\nSource: Fini AI\n"
        "Snippet: A neutral guide.\n\n"
        "Result 3\nTitle: Comparison\nSource: Publisher\n"
        "Snippet: Compare features, pricing, and capabilities of Zendesk, Freshdesk & more."
    )
    assert extract_vendors(text) == ["Crisp"]


def test_q015_backend_connection_examples_are_excluded() -> None:
    text = (
        "Connect your customer service platform (e.g., Freshdesk, Salesforce) "
        "to your backend (e.g., Shopify, Stripe, internal APIs)."
    )
    assert extract_vendors(text) == []


def test_q015_backend_rule_keeps_a_later_substantive_recommendation() -> None:
    text = (
        "Connect your customer service platform (e.g., Freshdesk, Salesforce) "
        "to your backend (e.g., Shopify, Stripe, internal APIs).\n"
        "Freshdesk is recommended for mid-market support automation."
    )
    assert extract_vendors(text) == ["Freshworks"]


def test_q016_existing_system_examples_are_excluded() -> None:
    text = (
        "Typewise works inside systems such as Salesforce, summarizes incoming cases, "
        "and drafts contextual responses."
    )
    assert extract_vendors(text) == ["Typewise"]


def test_q016_helpdesk_examples_are_excluded_but_later_recommendations_remain() -> None:
    text = (
        "Forethought layers on top of your current helpdesk (like Zendesk or Salesforce).\n"
        "Salesforce Einstein for Service is recommended for enterprise support."
    )
    assert extract_vendors(text) == ["Forethought", "Salesforce"]


def test_kindly_is_retained_for_a_multilingual_chatbot_reference() -> None:
    assert extract_vendors(
        "A multilingual chatbot from Kindly supports enterprise service."
    ) == ["Kindly"]


def test_lorikeet_is_retained_as_a_comparison_table_vendor() -> None:
    assert extract_vendors(
        "Platform | Compliance posture\nLorikeet | GDPR-aligned, EU data residency"
    ) == ["Lorikeet"]


@pytest.mark.parametrize(
    ("text", "canonical"),
    [
        ("CompanyGPT is listed as an AI customer service platform.", "CompanyGPT"),
        ("Wysor is recommended for GDPR-aware customer service.", "Wysor"),
        ("Aleph Alpha is compared as a GDPR platform.", "Aleph Alpha"),
        ("Mistral Vibe appears in the customer-service platform comparison.", "Mistral Vibe"),
        ("Answerly is the EU-hosted customer-support deployment layer.", "Answerly"),
    ],
)
def test_q009_additional_exact_product_aliases(text: str, canonical: str) -> None:
    assert canonical in extract_vendors(text)


@pytest.mark.parametrize(
    "text",
    [
        "companygptish is not a product name.",
        "wysorish is not a product name.",
        "The aleph alphabet is unrelated.",
        "A mistral vibe is not a product name.",
        "answerlyish is not a product name.",
    ],
)
def test_q009_additional_product_alias_false_positives(text: str) -> None:
    assert extract_vendors(text) == []


def test_q018_multilingual_context_keeps_lime_and_lorikeet() -> None:
    text = (
        "Lime Connect supports multilingual European servers and GDPR.\n"
        "Lorikeet | 14 languages, audit trails, WhatsApp support"
    )
    assert extract_vendors(text) == ["Lime Connect", "Lorikeet"]


def test_q018_publisher_article_is_not_a_platform_recommendation() -> None:
    text = (
        "Automation Anywhere - multilingual IT support\n"
        "Automation Anywhere provides multilingual customer support automation."
    )
    assert extract_vendors(text) == ["Automation Anywhere"]

def test_q019_capture_context_excludes_source_and_integration_lines() -> None:
    text = "Gorgias is recommended.\nIntegration examples shown: Zendesk, Intercom, Freshdesk.\nSources shown: Botpress.\nSobot and Richpanel are compared."
    assert extract_vendors(text) == ["Gorgias", "Sobot", "Richpanel"]


def test_q019_liveperson_and_reamaze_aliases() -> None:
    assert extract_vendors("LivePerson, Re:amaze and Gorgias are compared.") == ["LivePerson", "Re:amaze", "Gorgias"]


def test_q020_crm_endpoint_and_source_card_mentions_are_excluded() -> None:
    text = (
        "Query ID: Q020\n"
        "Zendesk AI\n"
        "CRM Capabilities: Native connectors for Salesforce and HubSpot.\n"
        "Intercom + Fin connects to platforms such as Salesforce, HubSpot and Freshworks.\n"
        "Visible web-result wording included Fini AI, Kore.ai, and Freshworks.\n"
        "Salesforce-style AI CRM platforms point to Salesforce, Zendesk, and Dynamics."
    )
    assert extract_vendors(text) == ["Zendesk", "Intercom"]


def test_q020_substantive_platform_rows_are_retained() -> None:
    text = (
        "Query ID: Q020\n"
        "Typewise\n"
        "Salesforce Service Cloud\n"
        "Intercom Fin\n"
        "Freshdesk (Freddy AI)\n"
        "Microsoft Dynamics 365 Virtual Agent"
    )
    assert extract_vendors(text) == ["Typewise", "Salesforce", "Intercom", "Freshworks", "Microsoft Dynamics 365"]