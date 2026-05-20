<template>
  <div class="not-found">
    <div class="not-found-content">
      <h1>404</h1>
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
  background-color: var(--color-bg-dark);
}

.not-found-content {
  text-align: center;
}

.not-found-content h1 {
  font-size: 6rem;
  font-weight: bold;
  color: var(--color-primary);
  margin-bottom: 1rem;
}

.not-found-content h2 {
  font-size: 2rem;
  margin-bottom: 1rem;
}

.not-found-content p {
  color: var(--color-text-secondary);
  margin-bottom: 2rem;
}
</style>
