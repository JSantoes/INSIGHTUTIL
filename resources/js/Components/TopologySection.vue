<template>
  <div class="topology-section">
    <!-- Cabeçalho NOC + Legenda de Saturação -->
    <div class="noc-header">
      <div class="noc-title-block">
        <div class="noc-title-row">
          <span :class="['live-beacon', { active: autoRefresh && !error }]"></span>
          <h2 class="noc-title">MAPA DE FLUXO · TOPOLOGIA DE HOSTS</h2>
        </div>
        <p class="noc-subtitle">
          Telemetria ao vivo ·
          <strong>{{ resumoExibido.total_hosts }}</strong> equipamentos ·
          <strong>{{ resumoExibido.enlaces_ativos }}</strong> enlaces ativos
          <span v-if="resumoExibido.enlaces_ativos > 0" class="noc-traffic-summary">
            · ▲ {{ formatBandwidth(resumoExibido.trafego_upload_total_kbps) }}
            · ▼ {{ formatBandwidth(resumoExibido.trafego_download_total_kbps) }}
          </span>
        </p>
      </div>

      <!-- Legenda de Saturação -->
      <div class="saturation-legend" aria-label="Legenda de saturação">
        <span class="legend-pill">
          <span class="legend-dot" style="background-color: #10b981; box-shadow: 0 0 8px #10b981;"></span>
          &lt; 50%
        </span>
        <span class="legend-pill">
          <span class="legend-dot" style="background-color: #f59e0b; box-shadow: 0 0 8px #f59e0b;"></span>
          50–75%
        </span>
        <span class="legend-pill">
          <span class="legend-dot" style="background-color: #f97316; box-shadow: 0 0 8px #f97316;"></span>
          75–90%
        </span>
        <span class="legend-pill">
          <span class="legend-dot" style="background-color: #ef4444; box-shadow: 0 0 8px #ef4444;"></span>
          &gt; 90%
        </span>
        <span class="legend-pill">
          <span class="legend-dot" style="background-color: #64748b;"></span>
          Sem dados
        </span>
      </div>
    </div>

    <!-- Barra de Controles -->
    <div class="noc-toolbar card">
      <div class="toolbar-group">
        <label class="toolbar-label" for="filtro-setor-topo">Setor</label>
        <select id="filtro-setor-topo" v-model="filtroSetor" class="noc-select">
          <option value="">Todos os setores</option>
          <option
            v-for="setorNode in setorNodesDisponiveis"
            :key="setorNode.id"
            :value="setorNode.id"
          >
            {{ setorNode.label }} ({{ setorNode.hosts_online || 0 }}/{{ setorNode.total_hosts || 0 }})
          </option>
        </select>

        <label class="toolbar-label" for="filtro-status-topo">Estado</label>
        <select id="filtro-status-topo" v-model="filtroStatus" class="noc-select">
          <option value="all">Todos</option>
          <option value="online">Somente online</option>
          <option value="warning">Inativos</option>
          <option value="offline">Offline</option>
          <option value="inactive_or_offline">Inativos / Offline</option>
        </select>

        <div class="layout-switch" role="group" aria-label="Modo de layout">
          <button
            type="button"
            :class="['switch-btn', { active: layoutMode === 'hierarchical' }]"
            @click="setLayoutMode('hierarchical')"
          >
            Hierárquico
          </button>
          <button
            type="button"
            :class="['switch-btn', { active: layoutMode === 'radial' }]"
            @click="setLayoutMode('radial')"
          >
            Radial NOC
          </button>
        </div>
      </div>

      <div class="toolbar-group">
        <!-- Controles de Zoom -->
        <div class="zoom-controls">
          <button type="button" class="tool-btn" title="Diminuir zoom" @click="zoomOut">−</button>
          <span class="zoom-readout">{{ Math.round(zoom * 100) }}%</span>
          <button type="button" class="tool-btn" title="Aumentar zoom" @click="zoomIn">+</button>
          <button type="button" class="tool-btn reset-btn" title="Centralizar mapa" @click="resetView">
            Reset
          </button>
        </div>

        <!-- Refresh Manual -->
        <button
          type="button"
          class="tool-btn"
          title="Atualizar agora"
          :disabled="refreshing"
          @click="loadTopologia"
        >
          <svg
            :class="['btn-svg', { spin: refreshing }]"
            width="15"
            height="15"
            viewBox="0 0 24 24"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path
              d="M1 4v6h6M23 20v-6h-6M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
        </button>

        <!-- Toggle Auto-Refresh 3s -->
        <button
          type="button"
          :class="['btn', 'btn-compact', autoRefresh ? 'btn-primary' : 'btn-secondary']"
          @click="toggleAutoRefresh"
        >
          <svg
            :class="['btn-svg', { spin: autoRefresh }]"
            width="14"
            height="14"
            viewBox="0 0 24 24"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
          >
            <path
              d="M1 4v6h6M23 20v-6h-6M20.49 9A9 9 0 0 0 5.64 5.64L1 10m22 4l-4.64 4.36A9 9 0 0 1 3.51 15"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          {{ autoRefresh ? `Auto ${Math.round(refreshIntervalMs / 1000)}s` : 'Manual' }}
        </button>
      </div>
    </div>

    <!-- Banner de erro não-bloqueante -->
    <div v-if="error" class="noc-error-banner">
      <span>{{ error }}</span>
      <button type="button" class="btn btn-secondary btn-compact" @click="loadTopologia">
        Tentar novamente
      </button>
    </div>

    <!-- Estado de carregamento inicial -->
    <div v-if="loading" class="noc-state card">
      <div class="spinner"></div>
      <p>Sincronizando topologia e enlaces ativos...</p>
    </div>

    <!-- Área Principal: Canvas SVG + Drawer Lateral -->
    <div v-else class="noc-stage">
      <div
        ref="canvasWrapper"
        :class="['noc-canvas-wrapper', { dragging: isDragging }]"
        @mousedown="startPan"
        @mousemove="onPan"
        @mouseup="endPan"
        @mouseleave="endPan"
        @wheel.prevent="onWheelZoom"
        @dblclick="resetView"
      >
        <svg
          class="noc-svg"
          :viewBox="`0 0 ${canvasWidth} ${canvasHeight}`"
          preserveAspectRatio="xMidYMid meet"
        >
          <defs>
            <!-- Grade NOC de fundo -->
            <pattern id="noc-grid-pattern" width="32" height="32" patternUnits="userSpaceOnUse">
              <circle cx="1.5" cy="1.5" r="1" fill="rgba(148, 163, 184, 0.16)" />
            </pattern>

            <!-- Glow para enlaces ativos -->
            <filter id="edge-glow" x="-30%" y="-30%" width="160%" height="160%">
              <feGaussianBlur stdDeviation="3.2" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>

            <!-- Gradiente do Core -->
            <linearGradient id="core-grad" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="#3b82f6" />
              <stop offset="100%" stop-color="#8b5cf6" />
            </linearGradient>
          </defs>

          <!-- Fundo quadriculado -->
          <rect width="100%" height="100%" fill="url(#noc-grid-pattern)" />

          <!-- Grupo com Pan + Zoom -->
          <g :transform="`translate(${pan.x}, ${pan.y}) scale(${zoom})`">
            <!-- ANÉIS GUIA NO MODO RADIAL -->
            <g v-if="layoutMode === 'radial'" class="radial-guides">
              <circle
                :cx="layoutCenter.x"
                :cy="layoutCenter.y"
                r="210"
                fill="none"
                stroke="rgba(59, 130, 246, 0.12)"
                stroke-dasharray="4 6"
              />
              <circle
                :cx="layoutCenter.x"
                :cy="layoutCenter.y"
                r="410"
                fill="none"
                stroke="rgba(148, 163, 184, 0.08)"
                stroke-dasharray="4 8"
              />
            </g>

            <!-- ENLACES (EDGES) -->
            <g class="edges-layer">
              <g
                v-for="edge in positionedEdges"
                :key="edge.id"
                :class="['edge-group', { 'edge-active': edge.ativo, 'edge-dimmed': isEdgeDimmed(edge) }]"
              >
                <!-- Camada de brilho difuso para enlace ativo -->
                <path
                  v-if="edge.ativo"
                  :d="edge.path"
                  fill="none"
                  :stroke="edge.color"
                  stroke-width="7"
                  stroke-linecap="round"
                  opacity="0.18"
                  filter="url(#edge-glow)"
                />

                <!-- Linha principal do enlace -->
                <path
                  :d="edge.path"
                  fill="none"
                  :stroke="edge.color"
                  :stroke-width="edge.ativo ? (edge.tipo === 'core_setor' ? 2.8 : 2.2) : 1.5"
                  :stroke-dasharray="edge.ativo ? 'none' : '5 6'"
                  :opacity="edge.ativo ? 0.92 : 0.48"
                  :class="{ 'edge-glow-stroke': edge.ativo }"
                  :style="edge.ativo ? { '--edge-color': edge.color } : {}"
                />

                <!-- Fluxo animado de pacotes (stroke-dashoffset) -->
                <path
                  v-if="edge.ativo"
                  :d="edge.path"
                  fill="none"
                  stroke="#f8fafc"
                  :stroke-width="edge.tipo === 'core_setor' ? 2.2 : 1.8"
                  stroke-linecap="round"
                  stroke-dasharray="7 19"
                  opacity="0.78"
                  class="packet-flow-path"
                  :style="{ animationDuration: edge.flowDuration }"
                />

                <!-- Rótulo de Enlace: métricas ativas apenas quando enlace está ativo -->
                <g
                  v-if="edge.ativo"
                  :transform="`translate(${edge.labelX}, ${edge.labelY})`"
                  class="edge-label-group"
                >
                  <rect
                    x="-76"
                    y="-19"
                    width="152"
                    height="38"
                    rx="7"
                    fill="rgba(15, 23, 42, 0.92)"
                    :stroke="edge.color"
                    stroke-width="1"
                  />
                  <text
                    x="-68"
                    y="-4"
                    class="edge-metric-text up-text"
                  >
                    ▲ {{ formatBandwidth(edge.upload_kbps) }}
                  </text>
                  <text
                    x="-68"
                    y="12"
                    class="edge-metric-text down-text"
                  >
                    ▼ {{ formatBandwidth(edge.download_kbps) }}
                  </text>

                  <!-- Badge de Carga -->
                  <rect
                    x="22"
                    y="-11"
                    width="48"
                    height="22"
                    rx="5"
                    :fill="edge.badgeBg"
                  />
                  <text
                    x="46"
                    y="4"
                    text-anchor="middle"
                    class="edge-load-badge-text"
                    :fill="edge.color"
                  >
                    {{ edge.carga !== null && edge.carga !== undefined ? `${Math.round(edge.carga)}%` : 'ON' }}
                  </text>
                </g>

                <!-- Rótulo mínimo para enlace inativo / offline (sem tráfego ou carga) -->
                <g
                  v-else
                  :transform="`translate(${edge.labelX}, ${edge.labelY})`"
                  class="edge-label-group"
                >
                  <rect
                    x="-34"
                    y="-11"
                    width="68"
                    height="22"
                    rx="5"
                    fill="rgba(15, 23, 42, 0.88)"
                    stroke="rgba(100, 116, 139, 0.55)"
                    stroke-width="1"
                  />
                  <text
                    x="0"
                    y="4"
                    text-anchor="middle"
                    class="edge-load-badge-text"
                    fill="#94a3b8"
                  >
                    {{ edge.status === 'warning' ? 'INATIVO' : 'OFFLINE' }}
                  </text>
                </g>
              </g>
            </g>

            <!-- NÓS (NODES) -->
            <g class="nodes-layer">
              <g
                v-for="node in positionedNodes"
                :key="node.id"
                :transform="`translate(${node.x}, ${node.y})`"
                :class="[
                  'node-group',
                  `node-${node.tipo}`,
                  {
                    selected: selectedNodeId === node.id,
                    offline: node.status === 'offline' || node.status === 'sem_dados'
                  }
                ]"
                @mousedown.stop
                @click.stop="selectNode(node.id)"
              >
                <!-- Halo pulsante quando selecionado ou Core -->
                <circle
                  v-if="selectedNodeId === node.id"
                  :r="node.radius + 11"
                  fill="none"
                  :stroke="node.color"
                  stroke-width="2"
                  stroke-dasharray="4 4"
                  class="selected-halo"
                />
                <circle
                  v-if="node.tipo === 'core'"
                  :r="node.radius + 8"
                  fill="none"
                  stroke="rgba(59, 130, 246, 0.35)"
                  stroke-width="2"
                  class="core-pulse-ring"
                />

                <!-- Corpo circular do nó -->
                <circle
                  :r="node.radius"
                  :fill="node.tipo === 'core' ? 'url(#core-grad)' : '#1e293b'"
                  :stroke="node.color"
                  :stroke-width="selectedNodeId === node.id ? 3.2 : (node.tipo === 'core' ? 2.5 : 2.2)"
                  class="node-circle"
                  :style="{ '--node-color': node.color }"
                />

                <!-- Ícone SVG: CORE (Servidor Backbone) -->
                <g v-if="node.tipo === 'core'" transform="translate(-14, -14)" stroke="#ffffff" stroke-width="2" fill="none">
                  <rect x="3" y="3" width="22" height="8" rx="2" />
                  <rect x="3" y="15" width="22" height="8" rx="2" />
                  <circle cx="8" cy="7" r="1.2" fill="#ffffff" stroke="none" />
                  <circle cx="8" cy="19" r="1.2" fill="#ffffff" stroke="none" />
                  <line x1="13" y1="7" x2="21" y2="7" stroke-linecap="round" />
                  <line x1="13" y1="19" x2="21" y2="19" stroke-linecap="round" />
                </g>

                <!-- Ícone SVG: SETOR (Switch / Hub de Rede) -->
                <g v-else-if="node.tipo === 'setor'" transform="translate(-12, -12)" :stroke="node.color" stroke-width="2" fill="none">
                  <rect x="2" y="6" width="20" height="12" rx="2.5" />
                  <circle cx="6.5" cy="12" r="1.3" :fill="node.color" stroke="none" />
                  <circle cx="11" cy="12" r="1.3" :fill="node.color" stroke="none" />
                  <circle cx="15.5" cy="12" r="1.3" :fill="node.color" stroke="none" />
                  <path d="M8 2v4M16 2v4M8 18v4M16 18v4" stroke-linecap="round" />
                </g>

                <!-- Ícone SVG: HOST (Estação / Servidor Monitorado) -->
                <g v-else transform="translate(-11, -11)" :stroke="node.color" stroke-width="1.9" fill="none">
                  <rect x="2" y="3" width="18" height="12" rx="2" />
                  <path d="M7 19h8M11 15v4" stroke-linecap="round" />
                  <path d="M5.5 10l2.2-2.2 2 1.8 3.2-3.4 2.6 2.3" stroke-linecap="round" stroke-linejoin="round" />
                </g>

                <!-- Badge de contador no Setor (online/total) -->
                <g v-if="node.tipo === 'setor'" transform="translate(20, -22)">
                  <rect
                    x="-16"
                    y="-9"
                    width="36"
                    height="18"
                    rx="9"
                    fill="#0f172a"
                    :stroke="node.color"
                    stroke-width="1.3"
                  />
                  <text x="2" y="4" text-anchor="middle" class="node-corner-badge">
                    {{ node.hosts_online || 0 }}/{{ node.total_hosts || 0 }}
                  </text>
                </g>

                <!-- Indicador de Túnel WebSocket Ativo no Host -->
                <g v-if="node.tipo === 'host'" transform="translate(19, -19)">
                  <circle
                    r="6.5"
                    fill="#0f172a"
                    :stroke="node.ws_conectado ? '#10b981' : '#475569'"
                    stroke-width="1.5"
                  />
                  <circle
                    r="3.2"
                    :fill="node.ws_conectado ? '#10b981' : '#64748b'"
                    :class="{ 'ws-dot-pulse': node.ws_conectado }"
                  />
                </g>

                <!-- Rótulo Principal (Nome) -->
                <text
                  :y="node.radius + 18"
                  text-anchor="middle"
                  class="node-label-primary"
                >
                  {{ truncateLabel(node.label, 20) }}
                </text>

                <!-- Sub-rótulo (IP / Subtítulo) -->
                <text
                  :y="node.radius + 33"
                  text-anchor="middle"
                  class="node-label-secondary"
                >
                  {{ nodeSubLabel(node) }}
                </text>
              </g>
            </g>
          </g>
        </svg>

        <!-- HUD Inferior Esquerdo (Botões Interativos de Filtro) -->
        <div class="canvas-hud">
          <div class="hud-stats" @mousedown.stop>
            <button
              type="button"
              :class="['hud-chip', { active: filtroSomenteComSetor || Boolean(filtroSetor) }]"
              title="Filtrar apenas hosts pertencentes a setores cadastrados"
              @click.stop="toggleFiltroSetores"
            >
              <span class="hud-dot" style="background: #3b82f6;"></span>
              {{ resumo.total_setores_ativos }} setores
            </button>
            <button
              type="button"
              :class="['hud-chip', { active: filtroStatus === 'online' }]"
              title="Exibir apenas hosts online"
              @click.stop="toggleFiltroStatus('online')"
            >
              <span class="hud-dot" style="background: #10b981;"></span>
              {{ resumo.hosts_online }} online
            </button>
            <button
              type="button"
              :class="['hud-chip', { active: filtroStatus === 'warning' }]"
              title="Exibir apenas hosts inativos"
              @click.stop="toggleFiltroStatus('warning')"
            >
              <span class="hud-dot" style="background: #f59e0b;"></span>
              {{ resumo.hosts_warning }} inativos
            </button>
            <button
              type="button"
              :class="['hud-chip', { active: filtroStatus === 'offline' }]"
              title="Exibir apenas hosts offline"
              @click.stop="toggleFiltroStatus('offline')"
            >
              <span class="hud-dot" style="background: #64748b;"></span>
              {{ resumo.hosts_offline + resumo.hosts_sem_dados }} offline
            </button>
            <button
              v-if="hasActiveFilters"
              type="button"
              class="hud-chip hud-chip-clear"
              title="Limpar filtros ativos"
              @click.stop="limparFiltros"
            >
              ✕ Limpar filtro
            </button>
          </div>
          <span class="hud-hint">Arraste para mover · Scroll para zoom · Clique em um nó para inspecionar</span>
        </div>

        <!-- Overlay quando não há hosts correspondentes ao filtro -->
        <div v-if="positionedNodes.length <= 1" class="canvas-empty-overlay">
          <p>Nenhum equipamento encontrado para o filtro selecionado.</p>
        </div>
      </div>

      <!-- DRAWER LATERAL DE INSPEÇÃO -->
      <aside :class="['inspector-drawer', { open: !!selectedNode }]">
        <template v-if="selectedNode">
          <div class="drawer-header">
            <div>
              <span class="drawer-type-tag">{{ nodeTypeLabel(selectedNode.tipo) }}</span>
              <h3 class="drawer-title">{{ selectedNode.label }}</h3>
              <p v-if="selectedNode.ip" class="drawer-sub-ip">{{ selectedNode.ip }}</p>
            </div>
            <button type="button" class="drawer-close" title="Fechar painel" @click="closeInspector">
              ✕
            </button>
          </div>

          <!-- CONTEÚDO DO DRAWER: HOST -->
          <div v-if="selectedNode.tipo === 'host'" class="drawer-body">
            <div class="drawer-badges-row">
              <span :class="['status-badge', selectedNode.status]">
                <span class="status-dot-sm" :style="{ backgroundColor: statusBadgeColor(selectedNode.status) }"></span>
                {{ statusText(selectedNode.status) }}
              </span>
              <span :class="['ws-badge', selectedNode.ws_conectado ? 'ws-on' : 'ws-off']">
                <span class="ws-indicator"></span>
                {{ selectedNode.ws_conectado ? 'Túnel WS Conectado' : 'WS Desconectado' }}
              </span>
            </div>

            <div class="drawer-meta-times">
              <div>
                <span class="meta-k">Última atividade</span>
                <span class="meta-v">{{ formatRelativeTime(selectedNode.last_seen) }}</span>
              </div>
              <div v-if="selectedNode.connected_at">
                <span class="meta-k">WS conectado há</span>
                <span class="meta-v">{{ formatRelativeTime(selectedNode.connected_at) }}</span>
              </div>
            </div>

            <!-- Tráfego Bidirecional e Métricas somente quando host está ativo -->
            <template v-if="selectedNode.status === 'online'">
              <div class="drawer-block">
                <h4 class="drawer-block-title">Fluxo de Rede em Tempo Real</h4>
                <div class="network-tiles">
                  <div class="net-tile up">
                    <span class="net-dir">▲ UPLOAD</span>
                    <strong class="net-val">{{ formatBandwidth(selectedNode.metricas?.rede_upload || 0) }}</strong>
                    <span class="net-raw">{{ (selectedNode.metricas?.rede_upload || 0).toFixed(1) }} kbps</span>
                  </div>
                  <div class="net-tile down">
                    <span class="net-dir">▼ DOWNLOAD</span>
                    <strong class="net-val">{{ formatBandwidth(selectedNode.metricas?.rede_download || 0) }}</strong>
                    <span class="net-raw">{{ (selectedNode.metricas?.rede_download || 0).toFixed(1) }} kbps</span>
                  </div>
                </div>
              </div>

              <div class="drawer-block">
                <h4 class="drawer-block-title">Métricas de Recursos</h4>
                <div class="drawer-bars">
                  <div class="d-bar-item">
                    <div class="d-bar-head">
                      <span>CPU</span>
                      <strong>{{ (selectedNode.metricas?.cpu_uso || 0).toFixed(1) }}%</strong>
                    </div>
                    <div class="d-bar-track">
                      <div
                        class="d-bar-fill"
                        :style="{
                          width: Math.min(selectedNode.metricas?.cpu_uso || 0, 100) + '%',
                          backgroundColor: utilizationColor(selectedNode.metricas?.cpu_uso, selectedNode.status)
                        }"
                      ></div>
                    </div>
                  </div>

                  <div class="d-bar-item">
                    <div class="d-bar-head">
                      <span>Memória RAM</span>
                      <strong>{{ (selectedNode.metricas?.ram_uso || 0).toFixed(1) }}%</strong>
                    </div>
                    <div class="d-bar-track">
                      <div
                        class="d-bar-fill"
                        :style="{
                          width: Math.min(selectedNode.metricas?.ram_uso || 0, 100) + '%',
                          backgroundColor: utilizationColor(selectedNode.metricas?.ram_uso, selectedNode.status)
                        }"
                      ></div>
                    </div>
                  </div>

                  <div class="d-bar-item">
                    <div class="d-bar-head">
                      <span>Disco</span>
                      <strong>{{ (selectedNode.metricas?.disco_uso || 0).toFixed(1) }}%</strong>
                    </div>
                    <div class="d-bar-track">
                      <div
                        class="d-bar-fill"
                        :style="{
                          width: Math.min(selectedNode.metricas?.disco_uso || 0, 100) + '%',
                          backgroundColor: utilizationColor(selectedNode.metricas?.disco_uso, selectedNode.status)
                        }"
                      ></div>
                    </div>
                  </div>

                  <div class="d-proc-row">
                    <span>Processos ativos</span>
                    <strong>{{ Math.round(selectedNode.metricas?.processos_total || 0) }}</strong>
                  </div>
                </div>
              </div>
            </template>

            <div v-else class="empty-mini">
              Host {{ selectedNode.status === 'warning' ? 'inativo' : 'offline' }} — telemetria de rede e uso de recursos indisponível enquanto o agente estiver desconectado.
            </div>

            <!-- Troca Rápida de Setor -->
            <div class="drawer-block">
              <h4 class="drawer-block-title">Atribuição de Setor</h4>
              <div class="sector-assign-box">
                <select
                  class="noc-select full-width"
                  :value="selectedNode.id_setor ?? ''"
                  :disabled="savingSetor"
                  @change="alterarSetorHost(selectedNode.id_host, $event.target.value)"
                >
                  <option value="">Sem Setor</option>
                  <option
                    v-for="s in setoresCatalogo"
                    :key="s.id_setor"
                    :value="s.id_setor"
                  >
                    {{ s.nome }}
                  </option>
                </select>
                <span v-if="setorFeedback" :class="['assign-feedback', setorFeedbackType]">
                  {{ setorFeedback }}
                </span>
              </div>
            </div>

            <!-- Inventário de Hardware -->
            <div class="drawer-block">
              <h4 class="drawer-block-title">Hardware &amp; Identidade</h4>
              <dl class="spec-list">
                <div class="spec-row">
                  <dt>Host ID</dt>
                  <dd>#{{ selectedNode.id_host }}</dd>
                </div>
                <div class="spec-row">
                  <dt>MAC Address</dt>
                  <dd class="mono">{{ selectedNode.mac_address || 'N/A' }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Sistema Operacional</dt>
                  <dd>{{ selectedNode.sistema_operacional || 'N/A' }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Processador</dt>
                  <dd>{{ selectedNode.cpu_modelo || 'N/A' }} ({{ selectedNode.cpu_nucleos || 0 }} núcleos)</dd>
                </div>
                <div class="spec-row">
                  <dt>RAM Total</dt>
                  <dd>{{ selectedNode.ram_total_gb || 0 }} GB</dd>
                </div>
                <div class="spec-row">
                  <dt>Armazenamento</dt>
                  <dd>{{ selectedNode.armazenamento_total_gb || 0 }} GB</dd>
                </div>
                <div v-if="selectedNode.gpu_modelo && selectedNode.gpu_modelo !== 'N/A'" class="spec-row">
                  <dt>GPU</dt>
                  <dd>{{ selectedNode.gpu_modelo }}</dd>
                </div>
              </dl>
            </div>
          </div>

          <!-- CONTEÚDO DO DRAWER: SETOR -->
          <div v-else-if="selectedNode.tipo === 'setor'" class="drawer-body">
            <div class="drawer-badges-row">
              <span :class="['status-badge', selectedNode.status]">
                <span class="status-dot-sm" :style="{ backgroundColor: statusBadgeColor(selectedNode.status) }"></span>
                {{ statusText(selectedNode.status) }}
              </span>
              <span class="ws-badge ws-on">
                {{ selectedNode.hosts_online || 0 }} / {{ selectedNode.total_hosts || 0 }} hosts online
              </span>
            </div>

            <p v-if="selectedNode.descricao" class="drawer-desc">
              {{ selectedNode.descricao }}
            </p>

            <div v-if="selectedNode.status === 'online'" class="drawer-block">
              <h4 class="drawer-block-title">Tráfego Agregado do Setor</h4>
              <div class="network-tiles">
                <div class="net-tile up">
                  <span class="net-dir">▲ UPLOAD</span>
                  <strong class="net-val">{{ formatBandwidth(selectedSetorEdge?.upload_kbps || 0) }}</strong>
                </div>
                <div class="net-tile down">
                  <span class="net-dir">▼ DOWNLOAD</span>
                  <strong class="net-val">{{ formatBandwidth(selectedSetorEdge?.download_kbps || 0) }}</strong>
                </div>
              </div>
            </div>
            <div v-else class="empty-mini">
              Nenhum host online exibido neste setor para o filtro atual.
            </div>

            <div v-if="selectedNode.carga_principal !== null && selectedNode.carga_principal !== undefined" class="drawer-block">
              <h4 class="drawer-block-title">Carga Média dos Hosts Ativos</h4>
              <div class="d-bar-item">
                <div class="d-bar-head">
                  <span>Saturação Média</span>
                  <strong>{{ Number(selectedNode.carga_principal).toFixed(1) }}%</strong>
                </div>
                <div class="d-bar-track">
                  <div
                    class="d-bar-fill"
                    :style="{
                      width: Math.min(selectedNode.carga_principal, 100) + '%',
                      backgroundColor: utilizationColor(selectedNode.carga_principal, selectedNode.status)
                    }"
                  ></div>
                </div>
              </div>
            </div>

            <div class="drawer-block">
              <h4 class="drawer-block-title">Hosts neste Setor ({{ hostsDoSetorSelecionado.length }})</h4>
              <div v-if="hostsDoSetorSelecionado.length === 0" class="empty-mini">
                Nenhum host vinculado a este setor.
              </div>
              <div v-else class="sector-hosts-list">
                <button
                  v-for="h in hostsDoSetorSelecionado"
                  :key="h.id"
                  type="button"
                  class="sector-host-item"
                  @click="selectNode(h.id)"
                >
                  <div class="sh-left">
                    <span
                      class="status-dot-sm"
                      :style="{ backgroundColor: utilizationColor(h.carga_principal, h.status) }"
                    ></span>
                    <div>
                      <div class="sh-name">{{ h.label }}</div>
                      <div class="sh-ip">{{ h.ip }}</div>
                    </div>
                  </div>
                  <div class="sh-right">
                    <span class="sh-load">
                      {{ h.carga_principal !== null && h.carga_principal !== undefined ? `${Math.round(h.carga_principal)}%` : 'OFF' }}
                    </span>
                    <span :class="['sh-ws', h.ws_conectado ? 'on' : 'off']">WS</span>
                  </div>
                </button>
              </div>
            </div>
          </div>

          <!-- CONTEÚDO DO DRAWER: CORE -->
          <div v-else class="drawer-body">
            <div class="drawer-badges-row">
              <span class="status-badge online">
                <span class="status-dot-sm" style="background-color: #10b981;"></span>
                Servidor Operacional
              </span>
            </div>
            <p class="drawer-desc">
              Núcleo central FastAPI responsável pelos túneis WebSocket dos agentes,
              agregação de topologia e persistência de séries temporais no TimescaleDB.
            </p>

            <div class="drawer-block">
              <h4 class="drawer-block-title">Tráfego Global Agregado</h4>
              <div class="network-tiles">
                <div class="net-tile up">
                  <span class="net-dir">▲ UPLOAD TOTAL</span>
                  <strong class="net-val">{{ formatBandwidth(resumo.trafego_upload_total_kbps) }}</strong>
                </div>
                <div class="net-tile down">
                  <span class="net-dir">▼ DOWNLOAD TOTAL</span>
                  <strong class="net-val">{{ formatBandwidth(resumo.trafego_download_total_kbps) }}</strong>
                </div>
              </div>
            </div>

            <div class="drawer-block">
              <h4 class="drawer-block-title">Resumo da Frota</h4>
              <dl class="spec-list">
                <div class="spec-row">
                  <dt>Setores Ativos</dt>
                  <dd>{{ resumo.total_setores_ativos }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Hosts Cadastrados</dt>
                  <dd>{{ resumo.total_hosts }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Enlaces Ativos</dt>
                  <dd>{{ resumo.enlaces_ativos }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Hosts Online</dt>
                  <dd>{{ resumo.hosts_online }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Hosts Inativos</dt>
                  <dd>{{ resumo.hosts_warning }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Hosts Offline / Sem dados</dt>
                  <dd>{{ resumo.hosts_offline + resumo.hosts_sem_dados }}</dd>
                </div>
                <div class="spec-row">
                  <dt>Última sincronização</dt>
                  <dd>{{ formatRelativeTime(resumo.atualizado_em) }}</dd>
                </div>
              </dl>
            </div>
          </div>
        </template>
      </aside>
    </div>
  </div>
</template>

<script>
import SystemController from '../Utils/SystemController';
import SystemModel from '../Utils/SystemModel';
import { getSettings, onSettingsChanged } from '../Utils/settingsStore';

export default {
  name: 'TopologySection',
  data() {
    const cfg = getSettings();
    return {
      controller: new SystemController(),
      model: new SystemModel(),
      loading: true,
      refreshing: false,
      error: null,
      autoRefresh: cfg.autoUpdate,
      refreshIntervalMs: cfg.refreshInterval,
      unsubscribeSettings: null,
      refreshTimer: null,
      resumo: {
        total_setores_ativos: 0,
        total_hosts: 0,
        enlaces_ativos: 0,
        hosts_online: 0,
        hosts_warning: 0,
        hosts_offline: 0,
        hosts_sem_dados: 0,
        trafego_download_total_kbps: 0,
        trafego_upload_total_kbps: 0,
        atualizado_em: null
      },
      nodes: [],
      edges: [],
      setoresCatalogo: [],
      filtroSetor: '',
      filtroSomenteComSetor: false,
      filtroStatus: 'all',
      layoutMode: 'hierarchical',
      selectedNodeId: null,
      savingSetor: false,
      setorFeedback: '',
      setorFeedbackType: 'success',
      // Viewport SVG + Pan/Zoom
      canvasWidth: 1200,
      canvasHeight: 680,
      zoom: 1,
      pan: { x: 0, y: 0 },
      isDragging: false,
      dragStart: { x: 0, y: 0 }
    };
  },
  computed: {
    layoutCenter() {
      return {
        x: this.canvasWidth / 2,
        y: this.canvasHeight / 2
      };
    },
    hasActiveFilters() {
      return (
        this.filtroStatus !== 'all' ||
        Boolean(this.filtroSetor) ||
        this.filtroSomenteComSetor
      );
    },
    setorNodesDisponiveis() {
      return this.nodes.filter(n => n.tipo === 'setor');
    },
    filteredGraph() {
      const core = this.nodes.find(n => n.tipo === 'core');
      if (!core) {
        return { nodes: [], edges: [] };
      }

      let setores = this.nodes.filter(n => n.tipo === 'setor');
      if (this.filtroSetor) {
        setores = setores.filter(s => s.id === this.filtroSetor);
      } else if (this.filtroSomenteComSetor) {
        setores = setores.filter(s => s.id !== 'setor-sem' && s.id_setor !== null && s.id_setor !== undefined);
      }

      const setorIdsPermitidos = new Set(setores.map(s => s.id));
      let hostEdges = this.edges.filter(
        e => e.tipo === 'setor_host' && setorIdsPermitidos.has(e.source)
      );

      const hostMap = new Map(
        this.nodes.filter(n => n.tipo === 'host').map(h => [h.id, h])
      );

      let hosts = hostEdges
        .map(e => hostMap.get(e.target))
        .filter(Boolean);

      if (this.filtroStatus === 'online') {
        hosts = hosts.filter(h => h.status === 'online');
      } else if (this.filtroStatus === 'warning') {
        hosts = hosts.filter(h => h.status === 'warning');
      } else if (this.filtroStatus === 'offline') {
        hosts = hosts.filter(h => h.status === 'offline' || h.status === 'sem_dados');
      } else if (this.filtroStatus === 'inactive_or_offline') {
        hosts = hosts.filter(h => h.status !== 'online');
      }

      const hostIdsVisiveis = new Set(hosts.map(h => h.id));
      const visibleHostMap = new Map(hosts.map(h => [h.id, h]));

      // Normaliza enlaces setor -> host: inativo/offline nunca exibe tráfego ou carga
      hostEdges = hostEdges
        .filter(e => hostIdsVisiveis.has(e.target))
        .map(e => {
          const h = visibleHostMap.get(e.target);
          const isOnline = h?.status === 'online';
          if (isOnline) return e;
          return {
            ...e,
            ativo: false,
            status: h?.status || 'offline',
            carga: null,
            download_kbps: 0,
            upload_kbps: 0
          };
        });

      // Se houver filtro de status, mostra somente setores que possuem hosts visíveis
      if (this.filtroStatus !== 'all') {
        const setoresComHostsVisiveis = new Set(hostEdges.map(e => e.source));
        setores = setores.filter(s => setoresComHostsVisiveis.has(s.id));
      }

      // Agrupa hosts visíveis por setor para recalcular cor, status, carga e tráfego do enlace core->setor
      const visiveisPorSetor = new Map();
      setores.forEach(s => visiveisPorSetor.set(s.id, []));
      hostEdges.forEach(e => {
        const h = visibleHostMap.get(e.target);
        if (h && visiveisPorSetor.has(e.source)) {
          visiveisPorSetor.get(e.source).push(h);
        }
      });

      const setorRecalculadoMap = new Map();
      const setoresFinais = setores.map(setor => {
        const visHosts = visiveisPorSetor.get(setor.id) || [];
        const visOnline = visHosts.filter(h => h.status === 'online');
        const visWarning = visHosts.filter(h => h.status === 'warning');

        let statusSetor = 'sem_dados';
        if (visOnline.length > 0) statusSetor = 'online';
        else if (visWarning.length > 0) statusSetor = 'warning';
        else if (visHosts.length > 0) statusSetor = 'offline';

        const cargasOnline = visOnline
          .map(h => h.carga_principal)
          .filter(v => v !== null && v !== undefined && !Number.isNaN(Number(v)));
        const cargaMedia =
          cargasOnline.length > 0
            ? Number((cargasOnline.reduce((acc, v) => acc + Number(v), 0) / cargasOnline.length).toFixed(1))
            : null;

        const uploadSetor = visOnline.reduce((acc, h) => acc + (Number(h.metricas?.rede_upload) || 0), 0);
        const downloadSetor = visOnline.reduce((acc, h) => acc + (Number(h.metricas?.rede_download) || 0), 0);

        const atualizado = {
          ...setor,
          status: statusSetor,
          carga_principal: cargaMedia,
          total_hosts: visHosts.length,
          hosts_online: visOnline.length,
          _uploadVisivel: Number(uploadSetor.toFixed(2)),
          _downloadVisivel: Number(downloadSetor.toFixed(2))
        };
        setorRecalculadoMap.set(setor.id, atualizado);
        return atualizado;
      });

      const setorEdges = this.edges
        .filter(e => e.tipo === 'core_setor' && setorRecalculadoMap.has(e.target))
        .map(e => {
          const s = setorRecalculadoMap.get(e.target);
          const ativo = (s.hosts_online || 0) > 0;
          return {
            ...e,
            ativo,
            status: s.status,
            carga: ativo ? s.carga_principal : null,
            upload_kbps: ativo ? s._uploadVisivel : 0,
            download_kbps: ativo ? s._downloadVisivel : 0
          };
        });

      return {
        nodes: [core, ...setoresFinais, ...hosts],
        edges: [...setorEdges, ...hostEdges]
      };
    },
    resumoExibido() {
      if (!this.hasActiveFilters) {
        return this.resumo;
      }
      const visHosts = this.filteredGraph.nodes.filter(n => n.tipo === 'host');
      const visOnline = visHosts.filter(h => h.status === 'online');
      return {
        ...this.resumo,
        total_hosts: visHosts.length,
        enlaces_ativos: visOnline.length,
        trafego_upload_total_kbps: visOnline.reduce((acc, h) => acc + (Number(h.metricas?.rede_upload) || 0), 0),
        trafego_download_total_kbps: visOnline.reduce((acc, h) => acc + (Number(h.metricas?.rede_download) || 0), 0)
      };
    },
    positionedGraph() {
      const { nodes, edges } = this.filteredGraph;
      if (nodes.length === 0) {
        return { nodes: [], edges: [] };
      }

      const core = nodes.find(n => n.tipo === 'core');
      const setores = nodes.filter(n => n.tipo === 'setor');
      const hosts = nodes.filter(n => n.tipo === 'host');

      const hostsPorSetor = new Map();
      setores.forEach(s => hostsPorSetor.set(s.id, []));
      edges
        .filter(e => e.tipo === 'setor_host')
        .forEach(e => {
          const h = hosts.find(item => item.id === e.target);
          if (h && hostsPorSetor.has(e.source)) {
            hostsPorSetor.get(e.source).push(h);
          }
        });

      const posMap = new Map();

      if (this.layoutMode === 'radial') {
        this._computeRadialPositions(core, setores, hostsPorSetor, posMap);
      } else {
        this._computeHierarchicalPositions(core, setores, hostsPorSetor, posMap);
      }

      const positionedNodes = nodes.map(node => {
        const pos = posMap.get(node.id) || { x: this.layoutCenter.x, y: this.layoutCenter.y };
        const radius = node.tipo === 'core' ? 38 : node.tipo === 'setor' ? 28 : 24;
        const color =
          node.tipo === 'core'
            ? '#3b82f6'
            : this.model.getUtilizationColor(node.carga_principal, node.status);

        return {
          ...node,
          x: pos.x,
          y: pos.y,
          radius,
          color
        };
      });

      const nodeById = new Map(positionedNodes.map(n => [n.id, n]));

      const positionedEdges = edges
        .map(edge => {
          const src = nodeById.get(edge.source);
          const dst = nodeById.get(edge.target);
          if (!src || !dst) return null;

          const color = edge.ativo
            ? this.model.getUtilizationColor(edge.carga, edge.status)
            : '#64748b';

          const curve = this._buildCurvePath(src, dst, edge.tipo);
          const totalTraffic = (edge.download_kbps || 0) + (edge.upload_kbps || 0);
          const durationSec = totalTraffic > 5000 ? 0.9 : totalTraffic > 500 ? 1.4 : 2.1;

          return {
            ...edge,
            color,
            path: curve.d,
            labelX: curve.midX,
            labelY: curve.midY,
            flowDuration: `${durationSec}s`,
            badgeBg: edge.ativo ? this._hexToRgba(color, 0.16) : 'rgba(100, 116, 139, 0.16)'
          };
        })
        .filter(Boolean);

      return { nodes: positionedNodes, edges: positionedEdges };
    },
    positionedNodes() {
      return this.positionedGraph.nodes;
    },
    positionedEdges() {
      return this.positionedGraph.edges;
    },
    selectedNode() {
      if (!this.selectedNodeId) return null;
      return (
        this.filteredGraph.nodes.find(n => n.id === this.selectedNodeId) ||
        this.nodes.find(n => n.id === this.selectedNodeId) ||
        null
      );
    },
    selectedSetorEdge() {
      if (!this.selectedNode || this.selectedNode.tipo !== 'setor') return null;
      return (
        this.filteredGraph.edges.find(
          e => e.tipo === 'core_setor' && e.target === this.selectedNode.id
        ) ||
        this.edges.find(
          e => e.tipo === 'core_setor' && e.target === this.selectedNode.id
        ) ||
        null
      );
    },
    hostsDoSetorSelecionado() {
      if (!this.selectedNode || this.selectedNode.tipo !== 'setor') return [];
      const sourceEdges = this.filteredGraph.edges.filter(
        e => e.tipo === 'setor_host' && e.source === this.selectedNode.id
      );
      const hostIds = new Set(sourceEdges.map(e => e.target));
      return this.filteredGraph.nodes.filter(n => n.tipo === 'host' && hostIds.has(n.id));
    }
  },
  mounted() {
    this.carregarSetoresCatalogo();
    this.loadTopologia();
    if (this.autoRefresh) {
      this.startAutoRefresh();
    }
    this.unsubscribeSettings = onSettingsChanged((cfg) => {
      this.refreshIntervalMs = cfg.refreshInterval;
      this.autoRefresh = cfg.autoUpdate;
      if (this.autoRefresh) {
        this.startAutoRefresh();
      } else {
        this.stopAutoRefresh();
      }
    });
  },
  beforeUnmount() {
    this.stopAutoRefresh();
    if (this.unsubscribeSettings) this.unsubscribeSettings();
  },
  methods: {
    async loadTopologia() {
      if (!this.loading) {
        this.refreshing = true;
      }
      try {
        const data = await this.controller.getTopologia();
        this.resumo = data.resumo || this.resumo;
        this.nodes = Array.isArray(data.nodes) ? data.nodes : [];
        this.edges = Array.isArray(data.edges) ? data.edges : [];
        this.error = null;
      } catch (err) {
        console.error('Erro ao carregar topologia:', err);
        this.error = `Não foi possível atualizar a topologia (${err.message}).`;
      } finally {
        this.loading = false;
        this.refreshing = false;
      }
    },
    async carregarSetoresCatalogo() {
      try {
        const lista = await this.controller.getSetores();
        this.setoresCatalogo = Array.isArray(lista) ? lista.filter(s => s.ativo) : [];
      } catch (err) {
        console.error('Erro ao carregar catálogo de setores:', err);
      }
    },
    async alterarSetorHost(idHost, novoSetorStr) {
      this.savingSetor = true;
      this.setorFeedback = '';
      try {
        const idSetor = novoSetorStr === '' ? null : Number(novoSetorStr);
        await this.controller.atribuirSetor(idHost, idSetor);
        this.setorFeedback = 'Setor atualizado com sucesso.';
        this.setorFeedbackType = 'success';
        await this.loadTopologia();
      } catch (err) {
        this.setorFeedback = `Erro: ${err.message}`;
        this.setorFeedbackType = 'error';
      } finally {
        this.savingSetor = false;
      }
    },
    toggleFiltroStatus(status) {
      this.filtroStatus = this.filtroStatus === status ? 'all' : status;
    },
    toggleFiltroSetores() {
      if (this.filtroSetor) {
        this.filtroSetor = '';
        this.filtroSomenteComSetor = false;
      } else {
        this.filtroSomenteComSetor = !this.filtroSomenteComSetor;
      }
    },
    limparFiltros() {
      this.filtroStatus = 'all';
      this.filtroSetor = '';
      this.filtroSomenteComSetor = false;
    },
    toggleAutoRefresh() {
      this.autoRefresh = !this.autoRefresh;
      if (this.autoRefresh) {
        this.startAutoRefresh();
      } else {
        this.stopAutoRefresh();
      }
    },
    startAutoRefresh() {
      this.stopAutoRefresh();
      this.refreshTimer = setInterval(() => {
        this.loadTopologia();
      }, this.refreshIntervalMs || 4000);
    },
    stopAutoRefresh() {
      if (this.refreshTimer) {
        clearInterval(this.refreshTimer);
        this.refreshTimer = null;
      }
    },
    setLayoutMode(mode) {
      this.layoutMode = mode;
      this.resetView();
    },
    selectNode(nodeId) {
      this.selectedNodeId = this.selectedNodeId === nodeId ? null : nodeId;
      this.setorFeedback = '';
    },
    closeInspector() {
      this.selectedNodeId = null;
      this.setorFeedback = '';
    },
    isEdgeDimmed(edge) {
      if (!this.selectedNodeId) return false;
      return edge.source !== this.selectedNodeId && edge.target !== this.selectedNodeId;
    },
    // ====== Layout Hierárquico ======
    _computeHierarchicalPositions(core, setores, hostsPorSetor, posMap) {
      const hostSpacing = 225;
      const minSetorWidth = 250;
      const setorGap = 60;

      const blocks = setores.map(setor => {
        const lista = hostsPorSetor.get(setor.id) || [];
        const cols = Math.min(Math.max(lista.length, 1), 5);
        const width = Math.max(cols * hostSpacing, minSetorWidth);
        return { setor, hosts: lista, width };
      });

      const totalWidth =
        blocks.reduce((acc, b) => acc + b.width, 0) +
        Math.max(blocks.length - 1, 0) * setorGap;

      const centerX = this.canvasWidth / 2;
      posMap.set(core.id, { x: centerX, y: 82 });

      let cursorX = centerX - totalWidth / 2;
      blocks.forEach(block => {
        const setorCenterX = cursorX + block.width / 2;
        posMap.set(block.setor.id, { x: setorCenterX, y: 270 });

        const count = block.hosts.length;
        if (count > 0) {
          const perRow = 5;
          block.hosts.forEach((host, idx) => {
            const row = Math.floor(idx / perRow);
            const col = idx % perRow;
            const itemsInRow = Math.min(perRow, count - row * perRow);
            const rowWidth = (itemsInRow - 1) * hostSpacing;
            const hostX = setorCenterX - rowWidth / 2 + col * hostSpacing;
            const hostY = 495 + row * 175;
            posMap.set(host.id, { x: hostX, y: hostY });
          });
        }

        cursorX += block.width + setorGap;
      });
    },
    // ====== Layout Radial (Backbone NOC) ======
    _computeRadialPositions(core, setores, hostsPorSetor, posMap) {
      const cx = this.layoutCenter.x;
      const cy = this.layoutCenter.y;
      posMap.set(core.id, { x: cx, y: cy });

      const totalSetores = setores.length;
      if (totalSetores === 0) return;

      const setorRadius = 210;
      const hostRadius = 410;
      const weights = setores.map(s => Math.max((hostsPorSetor.get(s.id) || []).length, 1));
      const totalWeight = weights.reduce((a, b) => a + b, 0);

      let currentAngle = -Math.PI / 2;
      setores.forEach((setor, idx) => {
        const slice = (weights[idx] / totalWeight) * Math.PI * 2;
        const midAngle = currentAngle + slice / 2;

        const sx = cx + Math.cos(midAngle) * setorRadius;
        const sy = cy + Math.sin(midAngle) * setorRadius;
        posMap.set(setor.id, { x: sx, y: sy });

        const lista = hostsPorSetor.get(setor.id) || [];
        const hostCount = lista.length;
        if (hostCount > 0) {
          const spread = Math.min(slice * 0.82, hostCount * 0.42);
          lista.forEach((host, hIdx) => {
            const frac = hostCount === 1 ? 0.5 : hIdx / (hostCount - 1);
            const angle = midAngle - spread / 2 + frac * spread;
            const hx = cx + Math.cos(angle) * hostRadius;
            const hy = cy + Math.sin(angle) * hostRadius;
            posMap.set(host.id, { x: hx, y: hy });
          });
        }

        currentAngle += slice;
      });
    },
    _buildCurvePath(src, dst, tipo) {
      if (this.layoutMode === 'hierarchical') {
        const dy = dst.y - src.y;
        const cp1x = src.x;
        const cp1y = src.y + dy * 0.48;
        const cp2x = dst.x;
        const cp2y = dst.y - dy * 0.48;
        const t = tipo === 'core_setor' ? 0.5 : 0.54;
        const midX = this._cubicPoint(src.x, cp1x, cp2x, dst.x, t);
        const midY = this._cubicPoint(src.y, cp1y, cp2y, dst.y, t);
        return {
          d: `M ${src.x} ${src.y} C ${cp1x} ${cp1y}, ${cp2x} ${cp2y}, ${dst.x} ${dst.y}`,
          midX,
          midY
        };
      }

      // Curva suave perpendicular no modo Radial
      const dx = dst.x - src.x;
      const dy = dst.y - src.y;
      const len = Math.hypot(dx, dy) || 1;
      const bend = tipo === 'core_setor' ? 22 : 16;
      const nx = (-dy / len) * bend;
      const ny = (dx / len) * bend;
      const qx = (src.x + dst.x) / 2 + nx;
      const qy = (src.y + dst.y) / 2 + ny;
      const midX = 0.25 * src.x + 0.5 * qx + 0.25 * dst.x;
      const midY = 0.25 * src.y + 0.5 * qy + 0.25 * dst.y;
      return {
        d: `M ${src.x} ${src.y} Q ${qx} ${qy}, ${dst.x} ${dst.y}`,
        midX,
        midY
      };
    },
    _cubicPoint(p0, p1, p2, p3, t) {
      const mt = 1 - t;
      return mt ** 3 * p0 + 3 * mt ** 2 * t * p1 + 3 * mt * t ** 2 * p2 + t ** 3 * p3;
    },
    // ====== Pan & Zoom ======
    zoomIn() {
      this.zoom = Math.min(Number((this.zoom + 0.15).toFixed(2)), 2.2);
    },
    zoomOut() {
      this.zoom = Math.max(Number((this.zoom - 0.15).toFixed(2)), 0.45);
    },
    resetView() {
      this.zoom = 1;
      this.pan = { x: 0, y: 0 };
    },
    onWheelZoom(event) {
      const delta = event.deltaY < 0 ? 0.1 : -0.1;
      const nextZoom = Math.min(Math.max(this.zoom + delta, 0.45), 2.2);
      this.zoom = Number(nextZoom.toFixed(2));
    },
    startPan(event) {
      if (event.button !== 0) return;
      this.isDragging = true;
      this.dragStart = {
        x: event.clientX - this.pan.x,
        y: event.clientY - this.pan.y
      };
    },
    onPan(event) {
      if (!this.isDragging) return;
      this.pan = {
        x: event.clientX - this.dragStart.x,
        y: event.clientY - this.dragStart.y
      };
    },
    endPan() {
      this.isDragging = false;
    },
    // ====== Helpers Visuais / Formatação ======
    utilizationColor(percent, status) {
      return this.model.getUtilizationColor(percent, status);
    },
    formatBandwidth(kbps) {
      return this.model.formatBandwidth(kbps);
    },
    statusText(status) {
      return this.model.getStatusText(status);
    },
    statusBadgeColor(status) {
      return this.model.getStatusColor(status);
    },
    nodeTypeLabel(tipo) {
      if (tipo === 'core') return 'SERVIDOR BACKBONE';
      if (tipo === 'setor') return 'HUB DE SETOR';
      return 'HOST MONITORADO';
    },
    nodeSubLabel(node) {
      if (node.tipo === 'core') return 'BACKEND · FASTAPI';
      if (node.tipo === 'setor') {
        const qtd = node.total_hosts || 0;
        return `${qtd} ${qtd === 1 ? 'equipamento' : 'equipamentos'}`;
      }
      return node.ip || 'Sem IP';
    },
    truncateLabel(text, maxLen) {
      if (!text) return '';
      return text.length > maxLen ? `${text.slice(0, maxLen - 1)}…` : text;
    },
    formatRelativeTime(isoString) {
      if (!isoString) return 'Sem registros';
      const diffMs = Date.now() - new Date(isoString).getTime();
      const sec = Math.max(Math.floor(diffMs / 1000), 0);
      if (sec < 5) return 'agora';
      if (sec < 60) return `há ${sec}s`;
      const min = Math.floor(sec / 60);
      if (min < 60) return `há ${min}min`;
      const hr = Math.floor(min / 60);
      if (hr < 24) return `há ${hr}h`;
      const days = Math.floor(hr / 24);
      return `há ${days}d`;
    },
    _hexToRgba(hex, alpha) {
      const clean = (hex || '#64748b').replace('#', '');
      const num = parseInt(clean, 16);
      const r = (num >> 16) & 255;
      const g = (num >> 8) & 255;
      const b = num & 255;
      return `rgba(${r}, ${g}, ${b}, ${alpha})`;
    }
  }
};
</script>

<style scoped>
.topology-section {
  animation: fadeIn 0.3s ease-in-out;
}

/* ====== Cabeçalho NOC ====== */
.noc-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 1.25rem;
  flex-wrap: wrap;
  margin-bottom: 1.25rem;
}

.noc-title-row {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  margin-bottom: 0.35rem;
}

.live-beacon {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background-color: #64748b;
  flex-shrink: 0;
}

.live-beacon.active {
  background-color: var(--color-success);
  box-shadow: 0 0 10px var(--color-success);
  animation: nocPulse 2s ease-in-out infinite;
}

@keyframes nocPulse {
  0%, 100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.55;
    transform: scale(1.22);
  }
}

.noc-title {
  font-size: 1.45rem;
  font-weight: 700;
  letter-spacing: 0.06em;
  color: var(--color-text-primary);
}

.noc-subtitle {
  font-size: 0.9rem;
  color: var(--color-text-secondary);
}

.noc-subtitle strong {
  color: var(--color-text-primary);
}

.noc-traffic-summary {
  font-family: monospace;
  color: #cbd5e1;
}

/* ====== Legenda de Saturação ====== */
.saturation-legend {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.legend-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  padding: 0.32rem 0.68rem;
  border-radius: 999px;
  font-size: 0.76rem;
  font-weight: 600;
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border);
  color: var(--color-text-primary);
}

.legend-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}

/* ====== Barra de Controles ====== */
.noc-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  flex-wrap: wrap;
  padding: 0.85rem 1.15rem;
  margin-bottom: 1rem;
}

.noc-toolbar:hover {
  border-color: var(--color-border);
  box-shadow: none;
}

.toolbar-group {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-wrap: wrap;
}

.toolbar-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--color-text-secondary);
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.noc-select {
  padding: 0.42rem 0.7rem;
  background-color: var(--color-bg-dark);
  border: 1px solid var(--color-border);
  border-radius: 0.375rem;
  color: var(--color-text-primary);
  font-size: 0.85rem;
  outline: none;
}

.noc-select:focus {
  border-color: var(--color-primary);
}

.noc-select.full-width {
  width: 100%;
}

.layout-switch {
  display: inline-flex;
  background-color: var(--color-bg-dark);
  border: 1px solid var(--color-border);
  border-radius: 0.4rem;
  padding: 2px;
}

.switch-btn {
  border: none;
  background: transparent;
  color: var(--color-text-secondary);
  padding: 0.32rem 0.68rem;
  border-radius: 0.3rem;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.switch-btn:hover {
  color: var(--color-text-primary);
}

.switch-btn.active {
  background-color: var(--lime-bg-active, rgba(132, 204, 22, 0.14));
  color: var(--lime-400, #a3e635);
  box-shadow: inset 0 0 0 1px var(--lime-border, rgba(132, 204, 22, 0.48));
}

.zoom-controls {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  background-color: var(--color-bg-dark);
  border: 1px solid var(--color-border);
  border-radius: 0.4rem;
  padding: 2px 4px;
}

.tool-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 28px;
  height: 28px;
  padding: 0 0.45rem;
  border: 1px solid transparent;
  border-radius: 0.3rem;
  background-color: transparent;
  color: var(--color-text-primary);
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.18s ease;
}

.tool-btn:hover {
  background-color: var(--color-bg-hover);
}

.tool-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.reset-btn {
  font-size: 0.76rem;
  color: var(--color-text-secondary);
}

.zoom-readout {
  min-width: 44px;
  text-align: center;
  font-size: 0.78rem;
  font-family: monospace;
  color: var(--color-text-secondary);
}

.btn-compact {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.42rem 0.8rem;
  font-size: 0.82rem;
}

.btn-svg {
  flex-shrink: 0;
}

.noc-error-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
  border-radius: 0.5rem;
  background-color: rgba(239, 68, 68, 0.14);
  border: 1px solid rgba(239, 68, 68, 0.35);
  color: #fecaca;
  font-size: 0.88rem;
}

.noc-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 5rem 2rem;
  gap: 1rem;
  color: var(--color-text-secondary);
}

.spinner {
  width: 40px;
  height: 40px;
  border: 3px solid var(--color-bg-hover);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

/* ====== Palco Principal (Canvas + Drawer) ====== */
.noc-stage {
  position: relative;
  border-radius: 0.65rem;
  border: 1px solid var(--color-border);
  overflow: hidden;
  background: radial-gradient(circle at 50% 28%, #13203b 0%, #091021 72%, #060b16 100%);
  box-shadow: 0 12px 32px rgba(2, 6, 23, 0.55);
}

.noc-canvas-wrapper {
  position: relative;
  width: 100%;
  height: 660px;
  cursor: grab;
  user-select: none;
  overflow: hidden;
}

.noc-canvas-wrapper.dragging {
  cursor: grabbing;
}

.noc-svg {
  width: 100%;
  height: 100%;
  display: block;
}

/* ====== Estilos SVG: Enlaces e Animações ====== */
.edge-group {
  transition: opacity 0.25s ease;
}

.edge-group.edge-dimmed {
  opacity: 0.24;
}

.edge-glow-stroke {
  filter: drop-shadow(0 0 6px var(--edge-color));
}

.packet-flow-path {
  animation-name: packetFlow;
  animation-timing-function: linear;
  animation-iteration-count: infinite;
}

@keyframes packetFlow {
  from {
    stroke-dashoffset: 52;
  }
  to {
    stroke-dashoffset: 0;
  }
}

.edge-label-group {
  pointer-events: none;
}

.edge-metric-text {
  font-family: 'Consolas', 'Courier New', monospace;
  font-size: 10.5px;
  font-weight: 600;
}

.up-text {
  fill: #93c5fd;
}

.down-text {
  fill: #6ee7b7;
}

.edge-load-badge-text {
  font-family: 'Segoe UI', sans-serif;
  font-size: 11px;
  font-weight: 700;
}

/* ====== Estilos SVG: Nós ====== */
.node-group {
  cursor: pointer;
}

.node-circle {
  transition: transform 0.2s ease, filter 0.2s ease;
  filter: drop-shadow(0 0 8px rgba(15, 23, 42, 0.85));
}

.node-group:hover .node-circle {
  filter: drop-shadow(0 0 12px var(--node-color));
}

.node-group.selected .node-circle {
  filter: drop-shadow(0 0 16px var(--node-color));
}

.selected-halo {
  animation: spinSlow 14s linear infinite;
  transform-origin: center;
}

@keyframes spinSlow {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.core-pulse-ring {
  animation: coreRingPulse 2.8s ease-in-out infinite;
}

@keyframes coreRingPulse {
  0%, 100% {
    opacity: 0.25;
  }
  50% {
    opacity: 0.75;
  }
}

.ws-dot-pulse {
  animation: nocPulse 1.8s ease-in-out infinite;
}

.node-corner-badge {
  font-size: 10px;
  font-weight: 700;
  fill: #f8fafc;
  font-family: monospace;
}

.node-label-primary {
  font-size: 12.5px;
  font-weight: 700;
  fill: var(--color-text-primary);
  pointer-events: none;
}

.node-label-secondary {
  font-size: 10.5px;
  font-family: 'Consolas', 'Courier New', monospace;
  fill: var(--color-text-secondary);
  pointer-events: none;
}

/* ====== HUD no Canvas ====== */
.canvas-hud {
  position: absolute;
  left: 1rem;
  bottom: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  pointer-events: none;
}

.hud-stats {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  pointer-events: auto;
}

.hud-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.3rem 0.72rem;
  border-radius: 999px;
  background-color: rgba(15, 23, 42, 0.88);
  border: 1px solid rgba(51, 65, 85, 0.85);
  font-size: 0.76rem;
  font-weight: 600;
  color: #f1f5f9;
  cursor: pointer;
  transition: border-color 0.15s ease, background-color 0.15s ease, transform 0.12s ease;
}

.hud-chip:hover {
  border-color: rgba(163, 230, 53, 0.65);
  background-color: rgba(30, 41, 59, 0.95);
}

.hud-chip.active {
  background-color: rgba(132, 204, 22, 0.22);
  border-color: #a3e635;
  color: #bef264;
  box-shadow: 0 0 10px rgba(132, 204, 22, 0.28);
}

.hud-chip-clear {
  background-color: rgba(127, 29, 29, 0.32);
  border-color: rgba(248, 113, 113, 0.55);
  color: #fecaca;
}

.hud-chip-clear:hover {
  border-color: #f87171;
  background-color: rgba(127, 29, 29, 0.5);
}

.hud-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.hud-hint {
  font-size: 0.74rem;
  color: var(--color-text-secondary);
  background-color: rgba(15, 23, 42, 0.72);
  padding: 0.22rem 0.6rem;
  border-radius: 0.35rem;
  width: fit-content;
}

.canvas-empty-overlay {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding-bottom: 5rem;
  pointer-events: none;
  color: var(--color-text-secondary);
  font-size: 0.92rem;
}

/* ====== Drawer Lateral de Inspeção ====== */
.inspector-drawer {
  position: absolute;
  top: 0;
  right: 0;
  width: 370px;
  max-width: 100%;
  height: 100%;
  background-color: rgba(15, 23, 42, 0.96);
  border-left: 1px solid var(--color-border);
  backdrop-filter: blur(8px);
  transform: translateX(100%);
  transition: transform 0.25s ease;
  display: flex;
  flex-direction: column;
  z-index: 20;
  box-shadow: -8px 0 28px rgba(2, 6, 23, 0.6);
}

.inspector-drawer.open {
  transform: translateX(0);
}

.drawer-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 1.15rem 1.25rem;
  border-bottom: 1px solid var(--color-border);
  background-color: rgba(30, 41, 59, 0.65);
}

.drawer-type-tag {
  display: inline-block;
  font-size: 0.7rem;
  font-weight: 700;
  letter-spacing: 0.08em;
  color: var(--color-primary);
  margin-bottom: 0.2rem;
}

.drawer-title {
  font-size: 1.12rem;
  font-weight: 700;
  color: var(--color-text-primary);
  word-break: break-word;
}

.drawer-sub-ip {
  font-size: 0.84rem;
  font-family: monospace;
  color: var(--color-text-secondary);
}

.drawer-close {
  background: transparent;
  border: 1px solid var(--color-border);
  color: var(--color-text-secondary);
  width: 30px;
  height: 30px;
  border-radius: 0.375rem;
  cursor: pointer;
  font-size: 0.9rem;
  flex-shrink: 0;
  transition: all 0.2s ease;
}

.drawer-close:hover {
  background-color: var(--color-bg-hover);
  color: var(--color-text-primary);
}

.drawer-body {
  padding: 1.15rem 1.25rem;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
}

.drawer-badges-row {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.status-badge,
.ws-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.28rem 0.65rem;
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
}

.status-badge.online {
  background-color: rgba(16, 185, 129, 0.16);
  color: var(--color-success);
}

.status-badge.warning {
  background-color: rgba(245, 158, 11, 0.16);
  color: var(--color-warning);
}

.status-badge.offline,
.status-badge.sem_dados {
  background-color: rgba(100, 116, 139, 0.2);
  color: #cbd5e1;
}

.status-dot-sm {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}

.ws-badge.ws-on {
  background-color: rgba(59, 130, 246, 0.15);
  color: #93c5fd;
  border: 1px solid rgba(59, 130, 246, 0.3);
}

.ws-badge.ws-off {
  background-color: rgba(100, 116, 139, 0.16);
  color: var(--color-text-secondary);
}

.ws-indicator {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background-color: currentColor;
}

.drawer-meta-times {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.65rem;
  padding: 0.7rem 0.85rem;
  border-radius: 0.5rem;
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border);
}

.meta-k {
  display: block;
  font-size: 0.72rem;
  color: var(--color-text-secondary);
}

.meta-v {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--color-text-primary);
}

.drawer-desc {
  font-size: 0.86rem;
  color: var(--color-text-secondary);
  line-height: 1.5;
}

.drawer-block {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.drawer-block-title {
  font-size: 0.76rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--color-text-secondary);
}

.network-tiles {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 0.65rem;
}

.net-tile {
  padding: 0.75rem;
  border-radius: 0.5rem;
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.net-tile.up {
  border-top: 2px solid #60a5fa;
}

.net-tile.down {
  border-top: 2px solid #34d399;
}

.net-dir {
  font-size: 0.7rem;
  font-weight: 700;
  color: var(--color-text-secondary);
}

.net-val {
  font-size: 1rem;
  font-family: monospace;
  color: var(--color-text-primary);
}

.net-raw {
  font-size: 0.72rem;
  color: var(--color-text-secondary);
  font-family: monospace;
}

.drawer-bars {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
  padding: 0.85rem;
  border-radius: 0.5rem;
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border);
}

.d-bar-item {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.d-bar-head {
  display: flex;
  justify-content: space-between;
  font-size: 0.82rem;
}

.d-bar-track {
  height: 7px;
  border-radius: 999px;
  background-color: var(--color-bg-hover);
  overflow: hidden;
}

.d-bar-fill {
  height: 100%;
  border-radius: 999px;
  transition: width 0.3s ease, background-color 0.3s ease;
}

.d-proc-row {
  display: flex;
  justify-content: space-between;
  padding-top: 0.5rem;
  border-top: 1px solid var(--color-border);
  font-size: 0.84rem;
  color: var(--color-text-secondary);
}

.d-proc-row strong {
  color: var(--color-text-primary);
}

.sector-assign-box {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.assign-feedback {
  font-size: 0.78rem;
  font-weight: 600;
}

.assign-feedback.success {
  color: var(--color-success);
}

.assign-feedback.error {
  color: var(--color-danger);
}

.spec-list {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  padding: 0.85rem;
  border-radius: 0.5rem;
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border);
}

.spec-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.75rem;
  font-size: 0.82rem;
  padding-bottom: 0.4rem;
  border-bottom: 1px solid rgba(51, 65, 85, 0.55);
}

.spec-row:last-child {
  padding-bottom: 0;
  border-bottom: none;
}

.spec-row dt {
  color: var(--color-text-secondary);
  flex-shrink: 0;
}

.spec-row dd {
  color: var(--color-text-primary);
  font-weight: 500;
  text-align: right;
  word-break: break-word;
}

.spec-row dd.mono {
  font-family: monospace;
}

.sector-hosts-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.sector-host-item {
  width: 100%;
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.65rem 0.8rem;
  border-radius: 0.45rem;
  background-color: var(--color-bg-card);
  border: 1px solid var(--color-border);
  color: var(--color-text-primary);
  cursor: pointer;
  text-align: left;
  transition: all 0.2s ease;
}

.sector-host-item:hover {
  border-color: var(--color-primary);
  background-color: var(--color-bg-hover);
}

.sh-left {
  display: flex;
  align-items: center;
  gap: 0.6rem;
}

.sh-name {
  font-size: 0.86rem;
  font-weight: 600;
}

.sh-ip {
  font-size: 0.75rem;
  font-family: monospace;
  color: var(--color-text-secondary);
}

.sh-right {
  display: flex;
  align-items: center;
  gap: 0.45rem;
}

.sh-load {
  font-size: 0.8rem;
  font-weight: 700;
  font-family: monospace;
}

.sh-ws {
  font-size: 0.68rem;
  font-weight: 700;
  padding: 0.12rem 0.38rem;
  border-radius: 0.25rem;
}

.sh-ws.on {
  background-color: rgba(16, 185, 129, 0.2);
  color: var(--color-success);
}

.sh-ws.off {
  background-color: rgba(100, 116, 139, 0.2);
  color: var(--color-text-secondary);
}

.empty-mini {
  font-size: 0.84rem;
  color: var(--color-text-secondary);
  padding: 0.75rem;
  border-radius: 0.45rem;
  background-color: var(--color-bg-card);
  border: 1px dashed var(--color-border);
}

@media (max-width: 768px) {
  .noc-canvas-wrapper {
    height: 540px;
  }

  .inspector-drawer {
    width: 100%;
  }
}
</style>
