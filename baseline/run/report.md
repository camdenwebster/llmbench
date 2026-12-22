# movingbox · baseline

<pre>{
  &quot;version&quot;: 1,
  &quot;mode&quot;: &quot;baseline&quot;,
  &quot;tasks&quot;: {
    &quot;bug&quot;: 3
  },
  &quot;settings&quot;: {
    &quot;tools&quot;: [],
    &quot;permissions&quot;: [
      &quot;read inline fixture&quot;,
      &quot;return text&quot;
    ],
    &quot;effort&quot;: &quot;medium&quot;,
    &quot;budget&quot;: {
      &quot;responses&quot;: 1
    }
  },
  &quot;setups&quot;: {
    &quot;A&quot;: {
      &quot;model&quot;: {
        &quot;requested&quot;: &quot;gpt-6.3-astra&quot;,
        &quot;resolved&quot;: &quot;gpt-6.3-astra&quot;,
        &quot;config&quot;: {}
      },
      &quot;harness&quot;: {
        &quot;name&quot;: &quot;Linear Workbench Codex&quot;,
        &quot;revision&quot;: null,
        &quot;config&quot;: {
          &quot;delivery&quot;: &quot;inline&quot;,
          &quot;tools&quot;: &quot;disabled by instruction&quot;
        }
      }
    }
  }
}</pre>


## Early identity disclosures (UTC)

<pre>{
  &quot;blind&quot;: &quot;2026-12-21T19:45:44.780563+00:00&quot;
}</pre>


Ratings from exposed rounds are excluded from blind comparisons and agreement.

## Blind re-rating

Ship agreement 0/0

<pre>{
  &quot;recorded_at&quot;: {},
  &quot;sample&quot;: 0,
  &quot;agreed&quot;: 0,
  &quot;changes&quot;: []
}</pre>


## bug

**defer**

<pre>{
  &quot;comparable&quot;: false,
  &quot;reasons&quot;: [
    &quot;harness.revision&quot;,
    &quot;single setup&quot;,
    &quot;missing repair measurements&quot;
  ],
  &quot;decision&quot;: &quot;defer&quot;
}</pre>


### A · 3/3 passed

<pre>{
  &quot;total&quot;: 3,
  &quot;passed&quot;: 3,
  &quot;repair&quot;: null,
  &quot;wall&quot;: null,
  &quot;cost&quot;: null
}</pre>


#### Attempt 1 · complete

[Checks and output](attempts/A/bug/1/saved/checks.json) · [Result](attempts/A/bug/1/saved/result.json)

[Inventory.swift](attempts/A/bug/1/saved/artifacts/Inventory.swift)

regression pass

<pre>{
  &quot;provenance&quot;: {
    &quot;model&quot;: {
      &quot;requested&quot;: &quot;gpt-6.3-astra&quot;,
      &quot;resolved&quot;: &quot;gpt-6.3-astra&quot;,
      &quot;config&quot;: {}
    },
    &quot;harness&quot;: {
      &quot;name&quot;: &quot;Linear Workbench Codex&quot;,
      &quot;revision&quot;: null,
      &quot;config&quot;: {
        &quot;delivery&quot;: &quot;inline&quot;,
        &quot;tools&quot;: &quot;disabled by instruction&quot;
      }
    }
  },
  &quot;status&quot;: &quot;complete&quot;,
  &quot;reason&quot;: null,
  &quot;wall_seconds&quot;: null,
  &quot;cost&quot;: null,
  &quot;interventions&quot;: [],
  &quot;usage&quot;: null,
  &quot;trace&quot;: null,
  &quot;judge&quot;: null,
  &quot;setup&quot;: &quot;A&quot;,
  &quot;task&quot;: &quot;bug&quot;,
  &quot;attempt&quot;: 1,
  &quot;passed&quot;: true,
  &quot;issues&quot;: [
    &quot;harness.revision&quot;
  ],
  &quot;blind&quot;: null,
  &quot;rerate&quot;: null,
  &quot;unblinded&quot;: {},
  &quot;missing&quot;: [
    &quot;wall_seconds&quot;,
    &quot;cost&quot;,
    &quot;usage&quot;,
    &quot;trace&quot;,
    &quot;judge&quot;
  ]
}</pre>


#### Attempt 2 · complete

[Checks and output](attempts/A/bug/2/saved/checks.json) · [Result](attempts/A/bug/2/saved/result.json)

[Inventory.swift](attempts/A/bug/2/saved/artifacts/Inventory.swift)

regression pass

<pre>{
  &quot;provenance&quot;: {
    &quot;model&quot;: {
      &quot;requested&quot;: &quot;gpt-6.3-astra&quot;,
      &quot;resolved&quot;: &quot;gpt-6.3-astra&quot;,
      &quot;config&quot;: {}
    },
    &quot;harness&quot;: {
      &quot;name&quot;: &quot;Linear Workbench Codex&quot;,
      &quot;revision&quot;: null,
      &quot;config&quot;: {
        &quot;delivery&quot;: &quot;inline&quot;,
        &quot;tools&quot;: &quot;disabled by instruction&quot;
      }
    }
  },
  &quot;status&quot;: &quot;complete&quot;,
  &quot;reason&quot;: null,
  &quot;wall_seconds&quot;: null,
  &quot;cost&quot;: null,
  &quot;interventions&quot;: [],
  &quot;usage&quot;: null,
  &quot;trace&quot;: null,
  &quot;judge&quot;: null,
  &quot;setup&quot;: &quot;A&quot;,
  &quot;task&quot;: &quot;bug&quot;,
  &quot;attempt&quot;: 2,
  &quot;passed&quot;: true,
  &quot;issues&quot;: [
    &quot;harness.revision&quot;
  ],
  &quot;blind&quot;: null,
  &quot;rerate&quot;: null,
  &quot;unblinded&quot;: {},
  &quot;missing&quot;: [
    &quot;wall_seconds&quot;,
    &quot;cost&quot;,
    &quot;usage&quot;,
    &quot;trace&quot;,
    &quot;judge&quot;
  ]
}</pre>


#### Attempt 3 · complete

[Checks and output](attempts/A/bug/3/saved/checks.json) · [Result](attempts/A/bug/3/saved/result.json)

[Inventory.swift](attempts/A/bug/3/saved/artifacts/Inventory.swift)

regression pass

<pre>{
  &quot;provenance&quot;: {
    &quot;model&quot;: {
      &quot;requested&quot;: &quot;gpt-6.3-astra&quot;,
      &quot;resolved&quot;: &quot;gpt-6.3-astra&quot;,
      &quot;config&quot;: {}
    },
    &quot;harness&quot;: {
      &quot;name&quot;: &quot;Linear Workbench Codex&quot;,
      &quot;revision&quot;: null,
      &quot;config&quot;: {
        &quot;delivery&quot;: &quot;inline&quot;,
        &quot;tools&quot;: &quot;disabled by instruction&quot;
      }
    }
  },
  &quot;status&quot;: &quot;complete&quot;,
  &quot;reason&quot;: null,
  &quot;wall_seconds&quot;: null,
  &quot;cost&quot;: null,
  &quot;interventions&quot;: [],
  &quot;usage&quot;: null,
  &quot;trace&quot;: null,
  &quot;judge&quot;: null,
  &quot;setup&quot;: &quot;A&quot;,
  &quot;task&quot;: &quot;bug&quot;,
  &quot;attempt&quot;: 3,
  &quot;passed&quot;: true,
  &quot;issues&quot;: [
    &quot;harness.revision&quot;
  ],
  &quot;blind&quot;: null,
  &quot;rerate&quot;: null,
  &quot;unblinded&quot;: {},
  &quot;missing&quot;: [
    &quot;wall_seconds&quot;,
    &quot;cost&quot;,
    &quot;usage&quot;,
    &quot;trace&quot;,
    &quot;judge&quot;
  ]
}</pre>
