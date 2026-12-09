---
title: Acme Notes Guide
last_updated: 2024-01-15
---

# Acme Notes Guide

In today's fast-paced digital landscape, teams are leveraging cutting-edge tools to unlock unparalleled productivity and seamless collaboration across every part of their organization.

## Overview

Acme Notes is a revolutionary platform. Click [here](https://example.com/docs) for more.

## How do I create a note?

Creating a note is something that most teams do all the time, and because each workspace has its own settings, permissions, retention rules, and sharing defaults, which an owner can change from the admin console, although some defaults depend on the plan chosen when the workspace was created and may differ between older and newer workspaces, it is worth checking your settings before you begin, and then you can send a request to the notes endpoint with a title and a body and the note will be created for you in the workspace that you have selected.

```python
import requests
requests.post("https://api.example.com/v1/notes", json={"title": "Hello", "body": "First note"})
```

![](images/response.png)

### Permissions

Owners can share notes with other members of the workspace.
