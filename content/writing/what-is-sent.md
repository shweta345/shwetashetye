---
title: "What is Sent?"
date: "2026-12-08"
description: "A product overview rewrite of the What is Sent documentation page, featuring Material Design 3 architecture and workflow diagrams."
tags: ["technical-writing", "information-architecture", "diagrams", "docs-redesign"]
build:
  list: never
---

Sent is a unified messaging platform that lets your product send SMS, MMS, RCS, and WhatsApp messages, along with programmable voice calls, through a single integration.

Instead of connecting separate SMS carriers and the WhatsApp Business API, building your own retry logic, or tracking country-by-country messaging regulations in app code, you tell Sent who to reach and what message to send. Sent checks which channels each customer's phone supports, formats your message for that channel, delivers it through local carriers, switches to a backup channel automatically if delivery fails, and reports live delivery status back to your app.

## Common use cases

* **Verification codes and security alerts:** Deliver one-time codes (2FA), password resets, and fraud alerts where a failed or delayed message locks a customer out.
* **Order, payment, and account updates:** Send order receipts, shipping notifications, and appointment reminders on the messaging app your customer actually opens.
* **Global messaging across regions:** Reach customers across countries with different messaging habits (such as WhatsApp in Latin America and SMS or RCS in the United States) without maintaining separate regional providers.
* **Interactive branded messages:** Send WhatsApp and Android RCS messages displaying your verified company logo and tap-to-reply buttons (such as *Track order* or *Confirm time*), with automatic fallback to standard SMS on phones that do not support rich messaging.

## Components

![Sent components](/img/writing/sent-building-blocks.svg)

* **[Sender Profiles](https://docs.sent.dm/start/concepts/sender-profiles):** Isolated workspaces under your organization that group phone numbers, WhatsApp Business Accounts, RCS sender identities, templates, and billing per brand or customer environment.
* **[Templates](https://docs.sent.dm/start/concepts/templates):** Reusable message layouts. Create a template once, and Sent automatically adds interactive buttons and media on WhatsApp and RCS or simplifies it to clean plain text on SMS.
* **[Contacts](https://docs.sent.dm/start/concepts/contacts):** Customer phone records that remember which channels a phone number supports and whether the customer has opted out.
* **[Routing and built-in compliance](https://docs.sent.dm/start/concepts/unified-messaging):** The delivery layer that selects the best channel per customer, handles regulatory requirements (US 10DLC registration, WhatsApp template review, RCS carrier vetting, and `STOP` opt-outs), and switches to a backup channel if delivery fails.
* **[Webhooks and Activities](https://docs.sent.dm/start/webhooks/getting-started):** Real-time notifications sent to your app whenever a message reaches a customer or a customer opts out, paired with a searchable [Activities log](https://app.sent.dm/dashboard/activities) in the Sent Dashboard.
* **[Official SDKs](https://docs.sent.dm/sdks) and Dashboard:** Client libraries in seven languages (TypeScript/JavaScript, Python, Go, Java, C#, PHP, and Ruby), a REST API, and a no-code Dashboard Playground.

## How it works

Suppose your app needs to send a login verification code to two customers: Ana in São Paulo (who primarily uses WhatsApp) and David in Chicago (who uses standard text messaging on Android).

![How Sent delivers a login verification code across two countries](/img/writing/sent-message-flow.svg)

1. **One send request:** Your app asks Sent to deliver your *Login verification* template to Ana's and David's phone numbers, passing in each customer's six-digit code. You do not need to write `if/else` rules to pick WhatsApp or SMS.
2. **Automatic channel matching and formatting:** Sent detects that Ana's number is active on WhatsApp and sends a branded WhatsApp message with a tap-to-copy button. For David, Sent delivers an RCS message with your verified sender badge in Google Messages (or standard SMS if his device has RCS disabled).
3. **Built-in backup delivery:** If Ana's phone is offline and WhatsApp cannot deliver within the timeout window, Sent automatically resends the verification code as a plain-text SMS so she is never locked out.
4. **Live delivery confirmation:** As soon as each message lands on the customer's phone, Sent logs the delivery in your Dashboard and notifies your backend via webhook.

## Supported channels

Sent brings four messaging channels together behind one send request, plus programmable voice calls per phone number:

| Channel | Role in your product | Key capabilities |
| :--- | :--- | :--- |
| **SMS** | Universal baseline and final backup | Reaches any mobile phone over carrier networks; handles regional sender IDs and US 10DLC registration at the platform level. |
| **MMS** | Carrier media messaging | Sends an image, video, document, or contact card over existing SMS numbers in the US, Canada, Puerto Rico, and Australia. |
| **RCS** | Verified rich messaging on Android | Displays your company logo, verified brand name, read receipts, a built-in `STOP` opt-out chip, and up to four tap-to-act suggestion chips in Google Messages, with automatic SMS fallback. |
| **WhatsApp** | Rich conversational messaging | Supports media headers, interactive buttons, verified business profiles, and read receipts, with WhatsApp template approvals submitted directly from Sent. |
| **Voice** | Programmable phone calls | Handles inbound and outbound phone calls on voice-enabled Sent numbers using webhook callback URLs. |

See [Channels](https://docs.sent.dm/start/concepts/channels) and [Voice](https://docs.sent.dm/start/concepts/voice) for regional availability and channel details.

## Try Sent in two minutes

You don't need a credit card or upfront business verification paperwork to try Sent. **Light onboarding** requires a verified email address and phone number, giving you immediate access to the Dashboard Playground and API, 6 pre-built verification templates, and up to 500 sends per day per template. You can complete full business verification later when you are ready to create custom templates and send from dedicated phone numbers.

## Next steps

* **[Try Sent without code](https://docs.sent.dm/start/try-sent):** Send a real test message from the Dashboard Playground in under two minutes.
* **[Follow the quickstart](https://docs.sent.dm/start/quickstart):** Set up your account and send your first message from the Playground or an SDK.
* **[Explore detailed use cases](https://docs.sent.dm/start/why-sent/use-cases):** See how teams use Sent for high-volume notifications, security alerts, and multi-channel campaigns.
* **[Compare your options](https://docs.sent.dm/start/why-sent/comparison):** Compare engineering effort and ongoing maintenance across Sent, direct carrier integrations, and building in-house.
