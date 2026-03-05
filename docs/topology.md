# Home Network Topology (Auto-generated)
_Generated: 2026-03-04 17:54:02_

```mermaid
flowchart TD
  ip_10_0_0_1["10.0.0.1\n(10.0.0.1)\n[Vantiva USA]"]:::gw
  ip_10_0_0_44["10.0.0.44\n(10.0.0.44)\n[Espressif]"]:::node
  ip_10_0_0_1 --> ip_10_0_0_44
  ip_10_0_0_55["10.0.0.55\n(10.0.0.55)\n[Private]"]:::node
  ip_10_0_0_1 --> ip_10_0_0_55
  ip_10_0_0_109["10.0.0.109\n(10.0.0.109)\n[Private]"]:::node
  ip_10_0_0_1 --> ip_10_0_0_109
  ip_10_0_0_121["10.0.0.121\n(10.0.0.121)\n[Intel Corporate]"]:::node
  ip_10_0_0_1 --> ip_10_0_0_121
  ip_10_0_0_177["10.0.0.177\n(10.0.0.177)\n[Espressif]"]:::node
  ip_10_0_0_1 --> ip_10_0_0_177
  ip_10_0_0_198["10.0.0.198\n(10.0.0.198)\n[Unknown]"]:::node
  ip_10_0_0_1 --> ip_10_0_0_198
  ip_10_0_0_242["10.0.0.242\n(10.0.0.242)\n[I&C Technology]"]:::node
  ip_10_0_0_1 --> ip_10_0_0_242
  ip_10_0_0_30["10.0.0.30\n(10.0.0.30)"]:::node
  ip_10_0_0_1 --> ip_10_0_0_30
  classDef gw fill:#ffd54f,stroke:#333,stroke-width:1px;
  classDef node fill:#e3f2fd,stroke:#333,stroke-width:1px;
```