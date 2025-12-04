---
title: Beispiel-Informationssicherheitskatalog
version: 1.0.0
oscal_version: "1.1.3"
published: "2025-01-01T00:00:00Z"
last_modified: "2025-01-01T00:00:00Z"
---

# Beispiel-Informationssicherheitskatalog

Dieser Katalog definiert beispielhafte Anforderungen zur Informationssicherheit
in einer Organisation. Er dient als Vorlage für eigene Kataloge, die aus
Markdown in OSCAL (Catalog) umgewandelt werden.

---

## Rollen

### owner

Title: System Owner
Description: Verantwortlich für den Betrieb und die Gesamtverantwortung eines Informationsverbunds oder Systems.

### sec-officer

Title: Security Officer
Description: Verantwortlich für die Erstellung, Pflege und Überwachung der Sicherheitsrichtlinien.

### it-ops

Title: IT Operations
Description: Verantwortlich für den technischen Betrieb von Systemen, Netzen und Plattformen.

---

## Parteien

### ORG-1

Name: Beispiel Organisation GmbH
Type: organization

### ORG-IT

Name: IT-Betriebsteam
Type: organization

### PERSON-1

Name: Max Mustermann
Type: person

### PERSON-2

Name: Erika Beispiel
Type: person

---

## Verantwortlichkeiten

### owner

Parties: ORG-1

### sec-officer

Parties: PERSON-1;ORG-1

### it-ops

Parties: PERSON-2;ORG-IT

---

## Back-matter

### res-is-policy

Title: Informationssicherheitsrichtlinie
Description: Übergeordnete Richtlinie zur Informationssicherheit der Organisation.
Rlink: https://example.com/policies/informationssicherheit.html
Media-Type: text/html

### res-password-policy

Title: Passwort-Richtlinie
Description: Vorgaben für den Umgang mit Authentifizierungsdaten.
Rlink: https://example.com/policies/passwort-richtlinie.pdf
Media-Type: application/pdf

---

## Gruppen und Kontrollen

### [ORG] Organisation und Richtlinien

Class: control-family

Overview:
Übergeordnete Familie von Kontrollen zu Organisation, Governance und Richtlinien.

#### [ORG-POL] Sicherheitsrichtlinien

Class: category

Overview:
Kontrollen zur Erstellung, Pflege und Kommunikation von Sicherheitsrichtlinien.

##### ORG-POL-1

Title: Erstellung einer Informationssicherheitsrichtlinie
Class: management
Status: active
Assessment-Method: INTERVIEW
Reference: https://example.com/policies/informationssicherheit.html
Related: ORG-POL-2

###### Statement

Die Organisation MUSS eine übergeordnete Informationssicherheitsrichtlinie
erstellen, die Ziele, Geltungsbereich, Verantwortlichkeiten und grundlegende
Sicherheitsprinzipien festlegt.

###### Guidance

- Die Richtlinie SOLLTE von der obersten Leitung genehmigt werden.
- Der Geltungsbereich SOLLTE alle relevanten Organisationseinheiten und IT-Systeme abdecken.
- Die Richtlinie SOLLTE regelmäßig (z. B. jährlich) überprüft und bei Bedarf aktualisiert werden.

---

##### ORG-POL-2

Title: Kommunikation der Informationssicherheitsrichtlinie
Class: operational
Status: active
Assessment-Method: INTERVIEW
Reference: https://example.com/intranet/is-awareness
Related: ORG-POL-1

###### Statement

Die Informationssicherheitsrichtlinie MUSS allen Mitarbeitenden und relevanten
externen Parteien in geeigneter Form bekanntgemacht werden.

###### Guidance

- Nutze interne Kommunikationskanäle (Intranet, Schulungen, Onboarding).
- Weise auf Verantwortlichkeiten und Meldewege bei Sicherheitsvorfällen hin.
- Dokumentiere die durchgeführten Kommunikations- und Sensibilisierungsmaßnahmen.

---

#### [ORG-RISK] Risikomanagement

Class: category

Overview:
Kontrollen zum Umgang mit Risiken für die Informationssicherheit.

##### ORG-RISK-1

Title: Durchführung regelmäßiger Risikoanalysen
Class: management
Status: active
Assessment-Method: INTERVIEW
Reference: https://example.com/processes/risk-management

###### Statement

Die Organisation MUSS regelmäßig Risikoanalysen für kritische Geschäftsprozesse
und IT-Systeme durchführen, um Bedrohungen, Schwachstellen und Auswirkungen zu
bewerten.

###### Guidance

- Definiere Kriterien für Kritikalität (z. B. Verfügbarkeit, Vertraulichkeit, Integrität).
- Nutze geeignete Methoden oder Standards (z. B. ISO 27005, BSI-Standard 200-3).
- Dokumentiere Ergebnisse und geplante Maßnahmen nachvollziehbar.

---

### [TECH] Technische Sicherheit

Class: control-family

Overview:
Kontrollen zur technischen Absicherung von Systemen, Endgeräten und Netzen.

#### [TECH-ENDP] Endgerätesicherheit

Class: category

Overview:
Kontrollen zur Sicherung von Arbeitsplatzrechnern, Servern und mobilen Endgeräten.

##### TECH-ENDP-1

Title: Härtung von Endgeräten
Class: technical
Status: active
Assessment-Method: EXAMINE
Reference: https://example.com/baselines/client-hardening;https://example.com/baselines/server-hardening

###### Statement

Endgeräte, die auf produktive Systeme oder vertrauliche Informationen zugreifen,
MÜSSEN gemäß definierten Härtungsvorgaben konfiguriert werden.

###### Guidance

- Erstelle Härtungsvorgaben für Client- und Serverbetriebssysteme.
- Deaktiviere nicht benötigte Dienste und Funktionen.
- Stelle sicher, dass Sicherheitsupdates zeitnah eingespielt werden.

---

##### TECH-ENDP-2

Title: Schutzmaßnahmen für mobile Endgeräte
Class: technical
Status: active
Assessment-Method: EXAMINE
Related: TECH-ENDP-1
Reference: https://example.com/policies/mobile-devices

###### Statement

Mobile Endgeräte MÜSSEN durch geeignete Maßnahmen (z. B. PIN/Passwort, Verschlüsselung,
Mobile-Device-Management) vor Verlust, Diebstahl und unbefugtem Zugriff geschützt werden.

###### Guidance

- Erzwinge Gerätesperre nach kurzer Inaktivität.
- Nutze Vollverschlüsselung, sofern technisch möglich.
- Implementiere Remote-Wipe-Funktionalität für verlorene oder gestohlene Geräte.

---

#### [TECH-NET] Netzwerksicherheit

Class: category

Overview:
Kontrollen zur Absicherung von Netzsegmenten, Perimetern und Netzwerkzugängen.

##### TECH-NET-1

Title: Veraltete Netzsegmentierungsrichtlinie
Class: management
Status: withdrawn
Assessment-Method: EXAMINE
Related: TECH-NET-2

###### Guidance

Diese Kontrolle ist veraltet und wurde durch TECH-NET-2 ersetzt.
Sie SOLLTE nicht mehr für neue Umsetzungen verwendet werden.

---

##### TECH-NET-2

Title: Netzsegmentierung nach Schutzbedarf
Class: technical
Status: active
Assessment-Method: EXAMINE
Reference: https://example.com/architecture/network-segmentation

###### Statement

Netzwerke MÜSSEN in Segmente mit unterschiedlichem Schutzbedarf unterteilt werden,
und der Verkehr zwischen den Segmenten MUSS durch geeignete Sicherheitsmechanismen
(z. B. Firewalls, ACLs) geregelt werden.

###### Guidance

- Definiere Netzsegmente für hoch schutzbedürftige Systeme (z. B. Finanz-, Personal- oder Produktionssysteme).
- Begrenze Zugriffe auf diese Segmente auf notwendige Kommunikationsbeziehungen.
- Überwache den Verkehr zwischen Segmenten auf Auffälligkeiten (z. B. IDS/IPS).