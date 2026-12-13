import { createApp } from 'vue';
import App from './Components/App.vue';
import router from './router';
import { applyTheme, getSettings } from './Utils/settingsStore';

// Importar CSS global
import '../css/app.css';

// Aplicar tema salvo antes da montagem
applyTheme(getSettings().darkTheme);

const app = createApp(App);

app.use(router);

app.mount('#app');
