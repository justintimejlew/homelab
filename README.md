<div align="center">

# Homelab - Beyond the Certifications

3-node HA Kubernetes (K3s) cluster managed with Flux GitOps and Renovate-driven image automation

![K3s](https://img.shields.io/badge/K3s-HA%20etcd-FFC61C?logo=k3s&logoColor=black)
![Flux](https://img.shields.io/badge/GitOps-Flux-5468FF?logo=flux&logoColor=white)
![Fedora](https://img.shields.io/badge/OS-Fedora%2044-51A2DA?logo=fedora&logoColor=white)
![Proxmox](https://img.shields.io/badge/Hypervisor-Proxmox-E57000?logo=proxmox&logoColor=white)

[Architecture](#architecture-overview) · [Roadmap](#roadmap) · [Lessons Learned](#lessons-learned--troubleshooting)

</div>

## Highlights
- 3-node HA control plane with etcd quorum and a kube-vip floating API VIP
- GitOps with Flux: everything in the cluster is declared in this repo
- VLAN-isolated cluster network (802.1Q) with no path to the home LAN
- Mixed bare-metal and Proxmox-virtualized nodes
- Public services exposed through a Cloudflare Tunnel
- Monitoring with Prometheus + Grafana via Helm
- Automated image updates via Renovate

## Introduction
After obtaining my RHCSA and RHCE, I realized quickly that even though certifications are helpful, what matters the most is what you do beyond the certifications.

This repo contains all of the configuration and documentation of my homelab. 

My homelab is the place where I can try out and learn new things.

In addition, by self-hosting applications, it makes me feel responsible for the entire process of deploying and maintaining an application from A to Z. It forces me to think about backup strategies, security, scalability and the ease of deployment and maintenance.

## Architecture Overview

```mermaid
flowchart TB
    ISP((Internet))
    SW["TP-Link TL-SG108E
    (Switch)"]
    RTR["GL.iNet GL-A1300
    (Router)"]
    ISP --- RTR
    RTR --- SW

    subgraph K3S["K3s Cluster - VLAN 10"]
        VIP{{kube-vip}}
        CF[cloudflared]
        subgraph CTRL["Control plane / etcd - 3-node quorum"]
            T480["ThinkPad T480
            (Node 1)"]
            NUC["Intel NUC7CJYHN
            (Node 2)"]
            M920["ThinkCentre M920Q
            (Node 3)"]
        end
        subgraph SVC["Services"]
            SITE[justintimejlew.com]
            LD[Linkding]
            ABS[AudioBookShelf]
            MEAL[Mealie]
            MON[Grafana]
        end
        FLUX ---| Deploys | SVC
        FLUX --- CTRL
        CF -->|routes to ClusterIP| SVC
    end
    CFT((Cloudflare Tunnel)) --- CF
   
    SW --- T480
    SW --- NUC
    SW --- M920

    GH[GitHub repo] -->|HTTPS + PAT| FLUX[Flux]    
    VIP -.-|floats between nodes| CTRL
```

## Hardware
I decided to use a combination of an old laptop and old mini computers because they are affordable, reliable, and compact since I travel a lot for work. In addition, I wanted to a combination of bare-metal with a hypervisor-virtualized in my cluster.
- Lenovo ThinkPad T480 (i7-8650U/24GB/512GB) — Fedora Workstation 44, primary node
- Intel NUC7CJYHN (J4025/16GB/256GB) — Proxmox VE + Fedora Server 44, second node
- Lenovo ThinkCentre M920Q (i7-8700T/16GB/512GB) — Fedora Server 44, third node
- GL.iNet GL-A1300 — travel/VPN router
- TP-Link TL-SG108E — managed switch
- CyberPower ST425 — UPS

## Software Stack
- OS: Fedora
- Orchestration: K3s
- GitOps: Flux (HTTPS/PAT auth)
- Networking: Cloudflare Tunnel exposes services externally — no LoadBalancer or Ingress controller needed; `cloudflared` routes directly to each service's ClusterIP from inside the cluster.

### VLAN 1 Configuration - Personal
| Device | IP |
|---|:---:|
| TL-SG108E Switch | .5 |
| GL-A1300 (VLAN 1 Gateway) | .8 |
| T480 (node) | .51 |
| DHCP (personal devices) | .100-.200 |

### VLAN 10 Configuration - Cluster
| Device | IP |
|---|:---:|
| GL-A1300 (VLAN 10 Gateway) | .1 |
| Promox Host Management | .5 |
| K3s VIP (kube-vip) | .10 |
| T480 (node1, control) | .11 |
| NUC (node2, control) | .12 |
| M920Q (node3, control) | .13 |

## Deployed Services

**Security Note:** Services such as Grafana, Linkding and AudioBookShelf are exposed only via outbound Cloudflare Tunnels, with no port-forwarding on my router. Cloudflare Access (Zero Trust) enforces GitHub SSO in the front of each app, except Mealie, on top of each app's own login.
| | Service | Purpose | Status |
|:---:|---|---|:---:|
| <img src="doc/img/site.svg" width="40" alt="Personal Website"> | **justintimejlew.com** | Personal website | ✅ [Live](https://justintimejlew.com) |
| <img src="doc/img/linkding.svg" width="40" alt="Linkding"> | **Linkding** | Bookmark manager | ✅ [Live](https://linkding.justintimejlew.com/) |
| <img src="doc/img/audiobookshelf.svg" width="40" alt="AudioBookShelf"> | **Audiobookshelf** | Audiobook server | ✅ [Live](https://audiobookshelf.justintimejlew.com) |
| <img src="doc/img/grafana.svg" width="40" alt="Grafana"> | **Grafana** | Observability & Monitoring | ✅ [Live](https://grafana.justintimejlew.com) |
| <img src="doc/img/mealie.svg" width="40" alt="Mealie"> | **Mealie** | Recipe/meal planning | ✅ [Live](https://mealie.justintimejlew.com)|

## Repo Structure

I decided to use Flux's recommended repository structure and below only shows the skeleton of the necessary levels using Linkding as an example...not all of my repository levels.
```
├── apps
│   ├── base
│   │   └── linkding
│   │       ├── deployment.yaml
│   │       ├── kustomization.yaml
│   │       ├── namespace.yaml
│   │       └── storage.yaml
│   └── staging
│       └── linkding
│           └── kustomization.yaml
├── clusters
│   └── staging
│       ├── apps.yaml
│       ├── flux-system
│       │   ├── gotk-components.yaml
│       │   ├── gotk-sync.yaml
│       │   └── kustomization.yaml
│       └── infrastructure.yaml
├── infrastructure
│   ├── base
│   │   └── kube-vip
│   │       ├── daemonset.yaml
│   │       ├── kustomization.yaml
│   │       └── rbac.yaml
│   └── staging
│       └── kube-vip
│           └── kustomization.yaml
└── monitoring
```

## Roadmap

| Category | Task | Status | Date |
|---|---|:---:|:---:|
| Networking | Segmented network on 802.1Q VLAN 10 trunk for security isolation | ✅ | 09/16/26 |
| Homelab | Joined M920Q as 3rd node for HA etcd quorum | ✅ | 09/27/26 |
| Networking | Exposed Linkding to the internet | ✅ | 10/19/26 |
| Networking | Set up Ingress with Traefik | ✅ | 10/23/26 |
| Observability | Added monitoring stack via Helm | ✅ | 11/09/26 |
| GitOps | Extended Flux GitOps patterns across staging and production environments | ✅ | 11/12/26 |
| Applications | Self-hosted personal website | ✅ | 11/15/26 |
| Applications | Exposed AudioBookShelf to the internet | ✅ | 11/16/26 |
| Networking | Reconfigured Grafana into Cloudflare tunnel | ✅ | 11/18/26 |
| Homelab | Resolved DiskPressure evictions and tune node-exporter probes | ✅ | 11/21/26 |
| Cloud & IaC | Stood up Terraform-managed repo/Azure foundation | ✅ | 11/25/26 |
| Cloud & IaC | Learned IaC fundamentals and how to use Terraform modules | ✅ | 11/27/26 |
| Applications | Exposed Mealie to the internet | ✅ | 11/29/26 |
| Cloud & IaC | Provisioned Azure Kubernetes Service (AKS) with Terraform | ✅ | 11/30/26 |
| Cloud & IaC | Deployed Postgres and connected n8n to it | ✅ | 12/02/26 |
| Cloud & IaC | Deployed n8n and expose it publicly | ✅ | 12/03/26 |
| Cloud & IaC | Learned how to sync secrets from Azure Key Vaults | ✅ | 12/05/26 |
| Cloud & IaC | Explored running databases in Kubernetes (CloudNativePG) | ✅ | 12/13/26 |
| Cloud & IaC | Configured and performed CNPG backup/restore workflows | ✅ | 12/13/26 |
| Cloud & IaC | Hardened AKS cluster access and apply operational best practices | ✅ | 12/14/26 |
| Cloud & IaC | Deployed a production-grade application with production-grade monitoring | ✅ | 12/17/26 |
| Cloud & IaC | Handled staging environment fixes and production cluster/customer onboarding | ✅ | 12/19/26 |
| Applications | Applied NetworkPolicies to current applications to isolate pod traffic | ✅ | 12/26/26 |

## Lessons Learned / Troubleshooting

<details>
<summary><strong>Flux silently failed on a typo: <code>app/v1</code> instead of <code>apps/v1</code></strong></summary>

A typo in the Linkding deployment manifest (`apiVersion: app/v1`) made Flux fail reconciliation with no clear error. I only found it by checking `flux get kustomizations`. `yamllint` did not flag it.

**Fix:** corrected the value to `apps/v1`.
</details>

<details>
<summary><strong>PVC volume definition errors blocked pod scheduling</strong></summary>

A malformed `persistentVolumeClaim` volume definition kept the Linkding pod from scheduling. The names of the volume blocks did not match, so Flux never reconciled or applied my changes.

**Fix:** aligned the volume names across the manifest sections.
</details>

<details>
<summary><strong>SSH auth failures across chezmoi, Flux, and DevPod</strong></summary>

SSH authentication failed consistently in my containerized and constrained environments.

**Fix:** switched to HTTPS + GitHub PAT everywhere.
</details>

<details>
<summary><strong>KUBECONFIG defaulting to a root-owned kubeconfig</strong></summary>

After I moved the cluster from Rancher on my iMac to K3s on my T480, `kubectl` commands failed with permission errors because they defaulted to `/etc/rancher/k3s/k3s.yaml` instead of `~/.kube/config`.

**Fix:** set `KUBECONFIG` in my `dot_zshrc`, which is managed by Chezmoi + Mise.
</details>

<details>
<summary><strong>SELinux blocking DevPod workspace mounts on Fedora</strong></summary>

DevPod worked when I ran it on Ubuntu. After I switched to Fedora, workspace mounts hit permission errors from SELinux.

**Fix:** used `semanage` and `restorecon` to set the `container_file_t` context instead of `user_file_t`, rather than running `setenforce 0`.
</details>

<details>
<summary><strong>VLAN segmentation surfaces silent firewall blocks</strong></summary>

Segmenting K3s nodes onto their own VLAN (isolated from the home network) exposed that Fedora's `firewalld` was blocking inter-node etcd traffic by default. The symptom was a 13+ minute hang on server join with `etcd: request timed out`, which is not an obvious firewall error.

**Fix:** explicitly open K3s's required ports on every server node:
- `6443/tcp` — API server
- `2379-2380/tcp` — etcd client/peer
- `8472/udp` — flannel VXLAN overlay
- `10250/tcp` — kubelet API
</details>

<details>
<summary><strong>Failed etcd joins leave stale state on the leader, not just the joining node</strong></summary>

A join attempt that fails partway (e.g. due to the firewall issue above) can register the joining node as an etcd learner on the *leader* before failing. Simply wiping the failed node (`k3s-uninstall.sh`) and retrying is not enough because the leader still holds a stale learner entry and rejects the retry with `duplicate node name found`.

**Fix:** on the leader, remove the stale member directly via `etcdctl member remove <id>`, and also check for/delete a leftover `<node>.node-password.k3s` secret in `kube-system` — K3s tracks node identity separately from etcd membership, and either one alone can cause a collision.
</details>

<details>
<summary><strong>kube-vip as a static pod is a single point of failure for HA</strong></summary>

I initially deployed kube-vip as a single static pod manifest on one control-plane node. This "worked" until that specific node went down, then the VIP went down with it, defeating the purpose of HA.

**Fix:** deploy kube-vip as a DaemonSet across all control-plane nodes (with RBAC for leader election), so any surviving node can claim the VIP via `vip_leaderelection`.
</details>

<details>
<summary><strong>A wiped node is not just a K3s problem — it can take Flux down too</strong></summary>

Resetting the control-plane node (`k3s-uninstall.sh`) during the VLAN migration also wiped Flux's CRDs, controllers, and git auth secret, since they were running as in-cluster resources. This was not obvious until `flux get kustomizations` failed with a missing-API-resource error days later.

**Fix:** since the bootstrap manifests (`gotk-components.yaml`, `gotk-sync.yaml`) were already committed to git, recovery was a straight `kubectl apply` of both — no new GitHub token needed unless the auth secret itself was also lost (it was, and had to be recreated with `flux create secret git`).
</details>

<details>
<summary><strong>Token rotation does not propagate automatically</strong></summary>

I wanted to learn how to rotate a token in the event that one needed to be changed.  Running `k3s token rotate` on the server only generates a new token, it does not update the token stored locally on any node (`/etc/systemd/system/k3s.service.env`).

**Fix:** manually update the token in each node's env file and restart k3s one node at a time, confirming quorum is maintained (2-of-3 minimum) before moving to the next.
</details>

<details>
<summary><strong>New app manifests were ignored because they weren't listed in <code>kustomization.yaml</code></strong></summary>

Flux only applies resources listed in `kustomization.yaml`. When I added `service.yaml` and `cloudflare.yaml` for the Cloudflare Tunnel, Flux skipped them with no error, so the app wasn't reachable.

**Fix:** added each new manifest to the `resources:` list, then committed, pushed, and ran `flux reconcile kustomization <name>`. Do this every time an app is added or updated.
</details>

<details>
<summary><strong>Ensure secret names are correct when creating them</strong></summary>

I accidentally copied the same <code>kubectl create secret</code> command using the <code>linkding-container-env</code> name, but the cronjob I created expected <code>renovate-container-env</code> name. The pod failed with a CreateContainerConfigError.

**Fix:** I was able to update the yaml file within my homelab and that allowed Flux to reconcile the changes correctly.
</details>

<details>
<summary><strong>Use one cloudflared deployment for all services on a tunnel</strong></summary>

I planned to add a second <code>cloudflared</code> deployment and a second <code>tunnel-credentials.yaml</code> for audiobookshelf, using the same tunnel as justintimejlew.com. Each <code>cloudflared</code> pod only knows the ingress rules in its own <code>config.yaml</code>. Cloudflare sends requests to any connector on the tunnel, so some requests would reach a pod with no rule for the hostname and return a 404.

**Fix:** I kept one <code>cloudflared</code> deployment in <code>apps/staging/justintimejlew</code> and added one ingress rule for each hostname in its ConfigMap. The rule for <code>audiobookshelf.justintimejlew.com</code> goes above the final <code>http_status:404</code> catch-all rule. I left <code>cloudflare.yaml</code> and <code>tunnel-credentials.yaml</code> commented out in the audiobookshelf kustomization.
</details>

<details>
<summary><strong>Use the full service name when the app is in another namespace</strong></summary>

My <code>cloudflared</code> pods run in the <code>justintimejlew</code> namespace and audiobookshelf runs in the <code>audiobookshelf</code> namespace. A short service name like <code>http://audiobookshelf:3005</code> only resolves inside the same namespace, so the tunnel could not find the service. I also considered adding <code>../audiobookshelf</code> to the justintimejlew kustomization. The <code>namespace</code> setting there would have moved the audiobookshelf resources into the wrong namespace.

**Fix:** I used the <code>&lt;service&gt;.&lt;namespace&gt;</code> format in the ingress rule: <code>http://audiobookshelf.audiobookshelf:3005</code>. I kept each app in its own kustomization. I also added a proxied CNAME for the subdomain that points to the tunnel, and I restarted <code>cloudflared</code> with <code>kubectl -n justintimejlew rollout restart deploy/cloudflared</code> because it does not reload its config when the ConfigMap changes.
</details>

<details>
<summary><strong>Encrypt the Grafana admin password with SOPS before exposing it to the internet</strong></summary>

I put the Grafana admin password in plain text as <code>adminPassword</code> in <code>release.yaml</code> and committed it to my public homelab repo. At that point Grafana was only reachable locally through a port forward, so it was low risk. Once I routed Grafana through the Cloudflare Tunnel, anyone could read that password in the repo and log in. The password also stays in the Git history after I remove it from the file.

**Fix:** I moved the password into a Kubernetes Secret and encrypted it with SOPS before I committed it. I created the Secret with <code>kubectl create secret generic grafana-admin --dry-run=client -o yaml</code> and encrypted it with <code>sops -e -i</code>. I used <code>read -rs</code> to enter the password so it never appeared on the screen or in my shell history. Then I pointed the Helm values at the Secret with <code>admin.existingSecret</code> and removed <code>adminPassword</code>. I confirmed that the values showed <code>ENC[AES256_GCM,...]</code> before I committed. I set a new password, because the old one is still in the Git history.
</details>

<details>
<summary><strong>T480 fan running constantly from workload spikes and liveness-probe restarts</strong></summary>

After adding Renovate and Grafana, my T480's fan was running at ~3,600 RPM all the time. `kubectl top` showed the cluster was mostly idle, but Renovate ran every hour on the T480, GNOME's file indexer (`localsearch`) was using ~40% CPU, and node-exporter had restarted 50 times. The restarts had exit code 143: the kubelet killed the pod because the 1s liveness probe timed out during load spikes.

**Fix:** I changed the Renovate CronJob to run every 3 hours and limited how many old jobs it keeps. I also increased node-exporter's probe `timeoutSeconds` to 5 and `failureThreshold` to 5 in the kube-prometheus-stack HelmRelease values. Then, I turned off GNOME Search Locations. Fan went from ~3,600 RPM to 0 RPM, and node-exporter has not restarted since.
</details>

<details>
<summary><strong>Pod evictions from Fedora Server's 15G default root volume</strong></summary>

While addressing my fan issues, I noticed dozens of Grafana, cloudflared and site pods were evicted on the M920Q. The node had briefly reported `DiskPressure`, and `df -h` showed the root filesystem was only 15G (81% used) on a 512GB disk. The Fedora Server installer leaves the rest of the volume group unallocated, and container images filled the root volume until kubelet's eviction threshold kicked in.

**Fix:** ran `lvextend -r -l +100%FREE /dev/fedora/root` on the M920Q and the NUC VM, pruned unused images with `k3s crictl rmi --prune`, and deleted the evicted pods.
</details>

<details>
<summary><strong>Non-root pods cannot write to local-path PVCs (fsGroup ignored)</strong></summary>

When I tried to prevent the Mealie pod from running as root by setting the `securityContext`, the pod started to crash. I learned that running Mealie as a non-root user with `fsGroup: 33` resulted in a CrashLoopBackOff error. K3s's default local-path storage is hostPath-backed, so `fsGroup` did not change ownership of the volume since the pod was already created. Even after deleting the pod, `/app/data` stayed root-owned, and the app could not write its SQLite database.

**Fix:** I added an init container that chowns the volume before the app starts. The pod-level `securityContext` keeps the main container non-root and prevents privilege escalation.
</details>

<details>
<summary><strong>CNPG restore failed: Outdated pinned version caused failures</strong></summary>

A restore on AKS kept failing with this error. The Barman Cloud plugin chart I pinned (`0.3.1`) shipped plugin v0.9.0, which was too old for CNPG operator 1.31. Helm chart versions don't match app versions, so the pin looked fine at a glance.

**Fix:** checked the sidecar image in `plugin-barman-cloud-config`, bumped the chart in `plugin-release.yaml` to one that ships plugin v0.15 or later, reconciled Flux, and deleted the pod.
</details>

<details>
<summary><strong>WAL archiving failing because the backup path pointed at the wrong storage account</strong></summary>

`kubectl cnpg status` showed WAL archiving as "Failing" with no recovery window. The plugin logs showed it couldn't reach storage: the ObjectStore's `destinationPath` pointed at `mercurybackupsstaging`, but the real account was `mercurybackupsstaging2`.

**Fix:** I had to correct the `destinationPath` in the ObjectStore, then I confirmed with `kubectl cnpg status` and `kubectl get backups.postgresql.cnpg.io`.
</details>

<details>
<summary><strong>CNPG recovery needs a new cluster name, and <code>bootstrap</code> can't be edited in place</strong></summary>

I tried to restore into the existing cluster, and it went "unrecoverable" because the `backupCatalog` was empty. `bootstrap` is immutable, so I could not just switch the cluster from `initdb` to `recovery`.

**Fix:** I ended up having to delete the cluster and its leftover PVCs, then recreated it under a new `metadata.name`, with `bootstrap.recovery` and an `externalClusters` entry whose `serverName` matches the original cluster's backups. I renamed the ScheduledBackup to match.
</details>

<details>
<summary><strong>n8n couldn't find the database: <code>ENOTFOUND customer1-db1-rw</code></strong></summary>

After I renamed the CNPG cluster, n8n still pointed at the old service name. CNPG names its read-write service `customer1-db2-rw`.

**Fix:** I had to set `DB_POSTGRESDB_HOST` to `customer1-db2-rw.customer1.svc.cluster.local`.
</details>

<details>
<summary><strong>Terraform <code>VaultAlreadyExists</code> after tearing down a Key Vault</strong></summary>

Deleting the resource group left the Key Vault soft-deleted, and I learned that vault names are globally unique. When I tried to reapply the plan, it failed.

**Fix:** I learned that running `az keyvault list-deleted` shows me the names of the key vaults and then I purged them with `az keyvault purge --name <name>`. I also learned that spaces or underlines are not permitted on the name and it has a 24 characters max limit.
</details>

<details>
<summary><strong>Flux extension failed to authenticate on a fresh AKS cluster</strong></summary>

With the system node pool tainted `CriticalAddonsOnly`, the Flux extension's managed identity could not be assigned to the VMSS until the user node pool existed. I noticed that Terraform created them in the wrong order.

**Fix:** I added `depends_on = [azurerm_kubernetes_cluster_node_pool.user]` to the `azurerm_kubernetes_cluster_extension` resource to ensure it was only assigned after the user node was created and confirmed.
</details>

<details>
<summary><strong>Implemented Entra ID auth to prevent access to AKS cluster even if <code>~/.kube/config</code> was compromised</strong></summary>

After I switched AKS from local RBAC to Entra ID + Kubernetes RBAC, `az aks get-credentials` gave me a kubeconfig that needs device-code login, and kubectl would not work without kubelogin. The "Cluster Reader" group also could not see the cluster in the portal until I gave it an Azure role.

**Fix:** I ran `sudo az aks install-cli` and `kubelogin convert-kubeconfig -l azurecli`, then assigned the Reader role to the group through Access control (IAM). Now anyone with my `~/.kube/config` still needs a login token.
</details>

<details>
<summary><strong><code>readOnlyRootFilesystem</code> broke n8n's temp and cache writes</strong></summary>

Locking the namespace to the `restricted` Pod Security Standard (PSS) with a read-only root filesystem left n8n with nowhere to write its temp files and cache.

**Fix:** I mounted `emptyDir` volumes at `/tmp` and `/home/node/.cache`, so the root filesystem stays immutable and only those paths are writable.
</details>

<details>
<summary><strong>A fresh deploy failed until Flux kustomizations were ordered correctly</strong></summary>

The CNPG Barman plugin needs cert-manager for its webhook certificates, and the customer databases need the plugin. Applying everything at once failed.

**Fix:** I learned that I had to chain the kustomizations with `depends_on`: `infra-controllers` → `infra-configs` → `cnpg-plugin` → `apps`.
</details>

<details>
<summary><strong>Any pod could reach any other pod until I added NetworkPolicies</strong></summary>

By default, every pod in a Kubernetes cluster can talk to every other pod. Mealie is open to the internet without Cloudflare Access, so if someone broke into it, they could have tried to reach my other apps and my LAN from there.

**Fix:** I added a `networkpolicy.yaml` for Mealie, Linkding and Audiobookshelf. Each app only accepts traffic from the `cloudflared` pods on its own port, and can only reach DNS and the internet. I learned that restricting egress also blocks DNS unless you allow port 53 to `kube-dns`. I also learned that one dash changes the meaning: `namespaceSelector` and `podSelector` in the same entry means AND, but as separate entries it means OR.
</details>

<details>
<summary><strong>A backup is not proven until you restore it</strong></summary>

After an audit of my homelab, I learned that all of my app data was on my T480 with no backups, so one failed disk would have lost everything. My first backup to Cloudflare R2 also failed with `Access Denied`, because the bucket name in my secret did not match the real bucket.

**Fix:** I set up a nightly CronJob that copies each SQLite database safely while the apps run, then uses restic to encrypt the data and send it to R2. I corrected the bucket name, encrypted the secret again with SOPS, and pushed it. Then I ran a separate restore test job that downloads the latest backup into temporary space and checks every database, without touching the live apps. I keep the restic password and SOPS age key in a password manager, because the backups cannot be opened without the password.
</details>
