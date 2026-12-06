# Kubelab — DevOps engineering roadmap

**Version:** 1.0 | **Baseline:** 2026-11-27 | **Status:** agreed learning direction

## 1. Mission and scope

Transition from experienced PHP/backend software engineering into employable DevOps, platform engineering or infrastructure-oriented roles, targeting remote European opportunities available from Bulgaria. Build independent operational competence, not a collection of installations or certificates. Continue applying for suitable jobs during training; do not wait for every advanced milestone.

The original 12-week hiring-first ambition is a planning horizon, not a promise. The expanded portfolio will take longer. Progress is determined by demonstrated competence, not calendar dates. No claim of professional production DevOps experience should be inferred from homelab work.

### Priority system
- **P1 — Core:** independently implement, explain, operate and troubleshoot. Required for our initial readiness assessment.
- **P2 — Portfolio:** deepen operational competence through complete projects; pursue selectively alongside applications.
- **P3 — Advanced:** understand trade-offs; implement only when justified by employment needs, resources or a specific learning gap.

### Change control (anti-drift agreement)
1. This file is the baseline; PROGRESS.md records execution. At the beginning of a session identify the active milestone and one primary objective.
2. Finish the active objective and its verification before starting unrelated technologies. A blocking prerequisite is a valid exception; record it.
3. Put new posts, tools and ideas in the parking lot. Evaluate relevance, technical accuracy, duplication, cost, prerequisites and job-market value. No automatic scope expansion.
4. A material change requires explicit agreement: record date, reason, affected milestone, what is deferred or replaced, and revised acceptance criteria. Increment roadmap version. Do not silently change architecture or priorities.
5. Review progress weekly or after a milestone; choose at most one active implementation objective. Revisit older skills through short exercises, not parallel new projects.
6. If conversation context is lost, provide both files. The agreed documents override stale conversational recollections. The mentor must not claim a file was updated unless it actually was.

## 2. Learning contract

**Understand → Build → Break → Investigate → Fix → Verify → Document → Explain independently → Revisit.**

- Approximately 30% focused theory and 70% hands-on work; adjust to actual gaps. Reserve regular time for interview practice and repetition.
- Teach essential concepts first, operational diagnostics second, advanced internals only when needed. Avoid documentation marathons and recursive rabbit holes.
- Learner writes configurations/scripts and chooses diagnostics; mentor reviews, challenges assumptions and explains gaps. Documentation and command references are allowed.
- For unfamiliar commands explain purpose, syntax, expected healthy output, relevant fields, what the evidence proves and does not prove. Filter large outputs. Learner interprets first when possible.
- Assistance levels: guided example; independent implementation from requirements; symptom-only incident with hints on request. Reduce assistance as competence grows.
- End each major milestone with an independent exercise and scenario-based mock interview. Revisit skills after a delay. Do not equate successful guided implementation with mastery.
- Use problem-first engineering: requirements, simplest viable design, alternatives, rationale, trade-offs, implementation, validation and failure recovery. Avoid redundant checks without a credible failure mode.
- If overwhelmed, consolidate rather than add technology. Keep one primary learning objective per session.

### Completion gate for every core milestone
- [ ] Explain the mechanism and why it is needed in own words.
- [ ] Independently implement a representative task using references.
- [ ] Demonstrate healthy behavior with evidence.
- [ ] Diagnose and recover a controlled failure; verify recovery.
- [ ] Document decisions, limitations and a reproducible runbook or incident report.
- [ ] Pass a scenario-based review; record gaps and revisit later.

## 3. Architecture baseline and decisions

- Physical Ubuntu Server homelab: Ryzen 5, 32 GB RAM, 1 TB SSD; VirtualBox as the single local provider. Native bootstrap and the Python CLI manage the local VM lifecycle; Ansible configures guests later. Use directory-based persistent VM storage on an existing filesystem; verify actual storage state before changes.
- Three-node **kubeadm** Kubernetes cluster, containerd, **Cilium** CNI with VXLAN, Kubernetes PodCIDR IPAM and kube-proxy retained. Control plane and two workers. Helm installed. Do not revert to k3s or assume eBPF kube-proxy replacement.
- The native bootstrap and Python CLI manage local VirtualBox infrastructure; **Ansible** manages guest configuration later. **Terraform** manages AWS infrastructure and emulated AWS APIs, not local VirtualBox provisioning.
- **GitHub Actions** primary CI: test, scan, build, publish immutable images. **Argo CD** primary Kubernetes GitOps delivery (not FluxCD). Helm packages workloads. GitLab CI is supplementary experience.
- Local-first AWS emulation (LocalStack or suitable equivalent after checking current licensing/API coverage); selected real AWS deployments remain required. Separate credentials, endpoints and state.
- Backups outside disposable VM storage. Secrets never committed. No deliberate faults against personal data, management access or host OS storage.
- One useful application through the full lifecycle before adding more runtimes. BookHub is not a fixed requirement.

## 4. Ordered execution plan

### Phase A — Core employability

#### A0 — Consolidate foundations (P1; ongoing review)
Linux processes, permissions, systemd, logs, CPU/memory/I/O, LVM/LUKS, filesystem capacity, SSH, Bash and Python diagnostics. Networking: IP/CIDR, routing, ARP, DNS, TCP/UDP, ports, NAT, firewall, namespaces, veth, bridges, container networking, reverse proxy, TLS. Docker: namespaces/cgroups, images/layers, volumes, networks, runtime, Compose, multi-stage builds. Ansible: inventory, variables, roles, idempotency, safe provisioning/destruction, secrets. Reproduce selected labs independently; explain packet paths and diagnose resource/network failures. Maintain short command references with examples and interpretation.

#### A1 — Kubernetes Services and DNS (P1; ACTIVE)
Consolidate existing cross-node Pod connectivity and VXLAN observations. Explain kubeadm, API server, etcd, scheduler, controllers, kubelet, containerd, CNI and kube-proxy roles. Trace Pod creation and request paths. Practice ClusterIP, selectors, EndpointSlices, CoreDNS, service discovery and cross-node requests. Diagnose missing endpoints, wrong ports and DNS failures. Start with a short review and one practical experiment; do not advance until the essential path is understood. Avoid deep Cilium BPF-map internals for now.

#### A2 — NetworkPolicy (P1)
Default deny, explicit ingress/egress, namespace/Pod selectors, DNS allowances, Cilium enforcement. Verify permitted and denied paths. Diagnose blocked app-to-database traffic without disabling security indiscriminately.

#### A3 — Kubernetes workload operations and Helm (P1)
Pods, Deployments, ReplicaSets, Services, namespaces, labels, configmaps, secrets, probes, requests/limits, scheduling, PVCs/storage classes, events and rollout status. Use get/describe/logs/events/exec/explain and filtered output. Helm chart structure, templates, values, render, install, upgrade, history and rollback. Deploy one useful application with database; test a failed rollout and recovery. Diagnose Pending, CrashLoopBackOff, ImagePullBackOff, OOMKilled, probe failures and node loss. Understand persistent data and migration limits of rollback.

#### A4 — End-to-end delivery (P1)
Use one small application (existing Laravel app or small FastAPI app; choose at milestone). Dockerfile, automated tests, lint/static analysis, security scanning, immutable image publishing, Helm and Argo CD reconciliation. Separate environment configuration, least-privilege credentials, deployment verification, drift correction and tested rollback via Git desired state. Add ingress, DNS and TLS (cert-manager where appropriate). Explain deployment strategies and safe database migrations. Establish baseline pipeline timings; optimize BuildKit/layer/dependency caches, .dockerignore, parallelism, base image compatibility and build-once promotion. Measure before/after rather than promise a five-minute target.

#### A5 — Operational observability and recovery (P1)
Prometheus, Grafana, application/infrastructure metrics, logs, alerting. Define SLIs, realistic SLOs, error budgets and burn-rate concepts; implement at least one meaningful SLO-based alert. k6 load tests: throughput, concurrency, p50/p95/p99, error rates, saturation. Diagnose latency after release, HTTP 503, database bottlenecks and resource pressure. Test application rollback, backup and restore. OpenTelemetry/tracing basics can follow. Produce first complete one-page postmortem and case study.

#### A6 — AWS and Terraform fundamentals, local-first (P1)
Before paid resources: check current pricing/credits, set agreed spending ceiling, budget alerts (not hard caps), tags, least privilege, cleanup procedure. Use LocalStack on a small dedicated VM or other suitable local setup; validate current licensing, persistence, service coverage and behavior before committing. Start around 2 vCPU/4 GB only if capacity permits. No paid emulator subscription by default. Use AWS CLI, Boto3 and Terraform with explicitly isolated local endpoints/credentials/state; never let a local test silently reach AWS.

AWS foundations: IAM users/roles/policies, STS, regions/AZs, VPC/subnets/routes, IGW/NAT, security groups/NACLs, DNS, EC2, S3, EBS, RDS, CloudWatch, ALB/NLB, ECR and service limits. Trace outbound API calls (DNS, TCP, TLS, HTTP, routing and NAT); explain why NAT does not permit unsolicited inbound access. Secure private database access via SSM forwarding or VPN plus database authorization. Compare EC2, ECS, Fargate, EKS and Lambda.

Terraform fundamentals: HCL, providers, resources/data sources, variables/outputs, dependency graph, plan/apply/destroy, state and resource identity. Practice locally where faithful; validate real IAM, VPC, OIDC, managed-service behavior and billing in AWS. First project: portfolio/documentation static hosting via private S3 origin, CloudFront, ACM and DNS. Bootstrap state separately; avoid assuming services are free.

#### A7 — Terraform operational competence and three-tier AWS application (P1)
Build a reduced-cost real AWS architecture using Terraform: public ALB, private app tier, EC2/launch template/Auto Scaling Group, private RDS, IAM, routing/NAT as needed, monitoring and secrets. Design multi-AZ reference architecture; provision full redundancy only when budget justifies it. Test health checks, scaling, private connectivity and recovery. Use disposable resources and time-limited deployments.

Required Terraform exercises and interview bank:
1. Import existing resource; compare import with replacement. Use -replace instead of deprecated taint.
2. Secrets: sensitive masks output, not necessarily state; restrict/encrypt state, use secret stores and supported ephemeral/write-only mechanisms where appropriate.
3. count vs for_each: remove collection member and observe resource identity/replacement.
4. Drift: change a disposable resource outside Terraform; compare normal and refresh-only plans, reconcile intentionally.
5. Remote S3 backend, encryption, versioning, supported locking; test concurrent changes and state access controls.
6. Separate dev/staging/prod state, credentials and permissions; explain workspace limitations.
7. local-exec vs remote-exec; prefer purpose-built configuration management/cloud-init where appropriate.
8. Partial apply failure: inspect state and actual resources, account/region/provider/dependencies, re-plan; no blind state rm or depends_on.
9. Refresh vs plan; use refresh-only mode rather than deprecated refresh command. Explain configuration/state/reality relationship.
10. Reusable versioned modules, provider aliases, stable interfaces and safe refactoring with moved blocks or controlled state migration.
11. Unexpected RDS replacement: interpret plan, distinguish reboot from replacement, prevent_destroy limitations, snapshots and supported migration/Blue-Green options; do not assume rollback restores data.
12. Split large state by lifecycle/ownership/environment; minimize blast radius. Practice state migration and explain remote-state access risks.
13. State-loss SOP: stop concurrent applies, inspect backend/version history, restore verified state or import resources, review plan before resuming. Practice only on disposable state.
14. Infrastructure CI/CD: fmt, validate, security scan, PR plan, review destructive changes/cost, approved apply from reviewed current configuration, verification, scheduled drift checks. OIDC short-lived AWS roles; protect sensitive plans and prevent stale/concurrent applies.
15. Multi-account standardized S3 module: encryption, versioning, public access block, IAM/bucket policies; design first, limited deployment later.

Cost investigation: Cost Explorer, budgets, allocation tags, idle resources, EBS/snapshots, NAT/data transfer, logs/retention, rightsizing and scaling. Simulate a doubled bill with fictional data rather than incur it. Verify cleanup after every cloud exercise.

**Phase A readiness review:** independent Linux/network/Docker/Kubernetes troubleshooting, CI/CD and rollback, Terraform/AWS fundamentals and one end-to-end case study. Begin or continue applications throughout; assess gaps against actual roles rather than wait for Phase C.

### Phase B — Complete operational portfolio

#### B1 — Secrets and environment security (P2)
External Secrets Operator with external secret store, locally emulated where supported, real AWS Secrets Manager and appropriate workload identity. Rotation, synchronization failure, least privilege, RBAC, environment isolation, registry credentials, TLS lifecycle, multi-cluster design. Never publish credentials or sensitive state. Scan images and dependencies; explain minimal base image trade-offs (Alpine is not universally best).

#### B2 — Automated backup and disaster recovery (P2)
Scheduled encrypted backups, retention, off-host storage, restore verification, database consistency, Kubernetes/etcd and GitLab recovery. Measure RPO/RTO. Practice S3 versioning/lifecycle and limited cross-region replication/failover (Route 53 where justified). Understand backup/restore, pilot light, warm standby, active-active; replication is not backup. Test loss of a disposable VM/data disk only after verified independent backups.

#### B3 — Self-hosted GitLab (P2)
Dedicated VM outside Kubernetes, Ansible-managed, separate data disk, DNS/TLS, Git SSH/HTTPS, firewall, admin/developer permissions, disabled public signup, tokens/keys/CI variables, SMTP, runner, scans, monitoring and backup/restore. Initial sizing proposal 4 vCPU/8 GB RAM, 30 GB OS + 50 GB data; verify actual capacity first. Diagnose 502, runner unavailable, TLS, SMTP, disk full and restore. GitHub Actions remains primary.

#### B4 — AWS container deployment alternatives (P2)
Reuse same app on ECS Fargate: ECR, task definition, task/execution roles, environment/secrets, service, ALB routing/health, CloudWatch logs, scaling and failure recovery, GitHub OIDC CI/CD. Compare ECS on EC2 and Fargate. Time-limited EKS deployment with Terraform, managed control plane, node capacity, IAM/workload identity, networking, ingress, Helm/Argo CD. Compare cost, complexity and responsibility with kubeadm. Do not maintain expensive environments permanently.

#### B5 — Kubernetes maintenance (P2)
Version skew, kubeadm upgrade order, etcd backup, CNI compatibility, cordon/drain/uncordon, PDBs, replicas and availability measurement. Test worker maintenance and workload continuity. Single control plane cannot demonstrate highly available control-plane upgrades; discuss limitation explicitly.

#### B6 — Additional applications and event-driven architecture (P2)
Only after first full lifecycle: candidate RunMetrics (FastAPI + Vue/React + PostgreSQL, optional Strava integration), PulseWatch (Go uptime monitor with concurrency and metrics), EventFlow (Java Spring Boot + RabbitMQ + PostgreSQL, retries). Names and scope provisional; prioritize operational variety over features. Python/Go infrastructure tooling such as exporter or Kubernetes client. Small serverless project: S3 upload → Python Lambda resize → output S3 + DynamoDB metadata + SNS notification; separate input/output to avoid recursive triggers, idempotency, retries, permissions, timeouts, concurrency and cold starts. Develop locally then validate selected real AWS behavior.

#### B7 — Portfolio and documentation publishing (P2)
Personal portfolio (minimal React/TypeScript/Vite or simpler static stack) plus MkDocs documentation site (Material theme proposed). Publish via CI/CD to appropriate AWS static hosting. Include architecture, decisions, runbooks, evidence, incident reports and measured results. Keep private IPs/credentials/sensitive logs out where appropriate. Clearly label simulated incidents and homelab experience. Use real accomplishments in CV and STAR interviews; no invented production experience.

### Phase C — Advanced / deferred (P3)
Multi-account AWS rollout, HA control plane, complex multi-region DR, advanced scaling, multi-cluster security, architecture redesign, Azure comparison, advanced Cilium/Hubble/eBPF/BGP/ClusterMesh, Gateway API when useful. Storage Gateway deferred unless jobs justify it. CloudFormation comparison conceptual; CDK/Pulumi/OpenTofu awareness; Bicep/Crossplane deferred. Certification optional. Do not implement every DR strategy or competing IaC tool. Analyze 20–30 relevant remote European vacancies before reprioritizing; this market study has not yet been performed.

## 5. Incident programme (throughout, not a final-only project)

Start with reversible manual faults after each milestone; later build a Python kubelab-chaos simulator with randomized scenarios, hidden cause, baseline checks, recovery state, emergency restore and scoped resource limits. Do not inspect injection code during an exercise. Mentor cannot secretly access the homelab; learner executes approved injections. No real customer data, host OS disk or management lockout. Keep recovery information accessible and verify baseline before the next fault.

Difficulty: (1) guided component and diagnostics; (2) known component, unknown cause; (3) symptoms only, unknown layer; (4) multiple faults, incomplete evidence and recovery priorities. Hints on request. Measure diagnostic reasoning, independence, detection/recovery time, validation and report quality, not speed alone.

Scenario bank (planning only; hide causes during exercises):
- Linux/storage: service stopped, controlled disk full, memory pressure, permissions, missing test mount, SSH/TLS issues.
- Networking: DNS, incorrect routes, firewall, NAT, MTU, packet loss, container port, cross-node connectivity.
- Kubernetes: wrong selector/port, missing secret, image pull, probes, Pending/OOM/restarts, policy, node failure, failed rollout, upgrade disruption.
- Delivery: slow pipeline, failed build, registry auth, bad Helm values, Argo CD drift/sync, failed deployment stage.
- Data: database connection exhaustion, locks, latency, backup restoration, failed migration.
- AWS/Terraform: partial apply, drift, state loss/locking, unexpected replacement, unhealthy ALB targets, private outbound failure, IAM denial, scaling failure, unexpected cost.
- Cross-layer: successful deploy but 503, intermittent latency, missing metrics, expired certificate, secrets sync failure, simultaneous symptoms.

Incident workflow: establish impact and timeline → ask clarifying questions → hypotheses → evidence and diagnostics → narrow search space → mitigate safely → identify root cause → permanent correction → verify user-facing recovery → prevention/postmortem.

Postmortem template: title/date; simulated or real lab event; impact; timeline; expected vs observed behavior; hypotheses and evidence; root cause; mitigation; permanent fix; validation metrics; prevention/actions; limitations; lessons. Keep one-page summary with detailed evidence linked.

## 6. Interview and portfolio assessment

Three levels: foundational explanation; independent operational competence; engineering judgment. Target independent competence in P1 and developing judgment. Every mock interview includes scenario follow-ups, safety, trade-offs and communication. Ask what changed, what evidence supports the hypothesis, what alternative exists and how recovery is verified. Do not reveal answers before learner attempts. Include all Terraform scenarios above plus AWS architecture/cost, ECS/EKS, error budgets, NAT, Kubernetes architecture/commands, Docker optimization, upgrades, rollback, secrets and incident redesign questions.

Use actual evidence: reproducible repository, tests, pipeline runs, architecture diagrams, measured before/after, backup restore and postmortems. Distinguish guided from independent work. No guaranteed hiring outcome.

## 7. Suggested repository organization

Existing ansible/, kubernetes/, labs/, monitoring/, projects/, scripts/, terraform/, docs/ retained. Add ROADMAP.md and PROGRESS.md at root; docs/troubleshooting/ for concise references; docs/incidents/ for completed incidents; docs/architecture/ for decisions; chaos/ for future simulator. Avoid restructuring merely for aesthetics.

## 8. Immediate next session

A1 only: review Kubernetes Service/DNS and cross-node packet path in own words; one small experiment chosen from existing lab; learner selects commands and interprets filtered results. Record gaps and evidence. Then progress to NetworkPolicy once the A1 gate is satisfied. No LocalStack, GitLab, AWS or new application architecture today.
