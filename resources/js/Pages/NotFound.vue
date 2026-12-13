<template>
  <div class="not-found">
    <div class="not-found-content card">
      <span class="eyebrow">// ROTA INVÁLIDA</span>
      <h1>[404]</h1>
      <h2>Página não encontrada</h2>
      <p>A página que você está procurando não existe.</p>
      <button @click="goHome" class="btn btn-primary">
        Voltar para o Dashboard
      </button>
    </div>
  </div>
</template>

<script>
export default {
  name: 'NotFound',
  methods: {
    goHome() {
      this.$router.push('/');
    }
  }
}
</script>

<style scoped>
.not-found {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background-color: var(--bg-body);
  padding: var(--space-24);
}

.not-found-content {
  text-align: center;
  max-width: 420px;
  width: 100%;
  padding: var(--space-32) var(--space-28);
}

.not-found-content h1 {
  font-family: var(--font-mono);
  font-size: var(--fs-entity-title);
  font-weight: var(--fw-bold);
  letter-spacing: var(--ls-tight);
  color: var(--lime-400);
  margin-bottom: var(--space-8);
}

.not-found-content h2 {
  font-family: var(--font-sans);
  font-size: var(--fs-card-title);
  font-weight: var(--fw-bold);
  color: var(--text-primary);
  margin-bottom: var(--space-8);
}

.not-found-content p {
  font-family: var(--font-sans);
  font-size: var(--fs-body);
  color: var(--text-secondary);
  margin-bottom: var(--space-24);
}
</style>
