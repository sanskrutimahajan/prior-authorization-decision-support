# ADR 015: Power Apps reaches the local API through the on-premises data gateway

**Status: Accepted.** A polling alternative was considered and rejected
([ADR 026](026-worker-polls-dataverse-rejected.md)). Still to verify before Phase 5: that the owner's Power
Apps plan includes custom connectors and the gateway, and whether a gateway connection can carry the
users' Entra ID tokens to the API (ADR 024).

**Context.** The existing Power Apps app runs in Microsoft's cloud; the API and the local LLM run on a
machine inside the (simulated) provider network (ADR 001). Microsoft documents that private APIs used by
custom connectors can be reached through an
[on-premises data gateway](https://learn.microsoft.com/en-us/connectors/custom-connectors/), and that only
gateway admins can create connections for custom connectors
([gateway management](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/gateway-management)).
An app that uses a custom connector or an on-premises gateway is a Premium app, so users need a per-app or
per-user plan ([license designation](https://learn.microsoft.com/en-us/power-apps/maker/canvas-apps/license-designation)).

**Options considered.** (a) Public tunnel to the laptop. (b) Host the API and model in the cloud.
(c) On-premises data gateway with a custom connector.

**Decision.** (c), the standard pattern for cloud apps reaching systems inside a hospital network. The
connector is built from the API's OpenAPI spec; traffic uses TLS (ADR 013).

**Consequences.** Requires a Premium-capable plan and gateway admin rights, both still to verify for the
owner's environment. Case data passes through Microsoft's cloud (ADR 001 amendment).

## Amendment (2026-12-20; see ADR 029)

Staff now work cases in an app launched from the EHR. Power Apps remains, as the authorization team's
queue and KPI dashboard, and still reaches the local API through a custom connector and the on-premises
data gateway as decided above. The open verification items above still apply to that use.
