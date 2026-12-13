import { createRouter, createWebHistory } from 'vue-router';
import Dashboard from './Pages/Dashboard.vue';
import Login from './Pages/Login.vue';
import NotFound from './Pages/NotFound.vue';
import { isAuthenticated, restoreSession } from './Utils/auth';

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: Login
  },
  {
    path: '/',
    name: 'Dashboard',
    component: Dashboard
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'NotFound',
    component: NotFound
  }
];

const router = createRouter({
  history: createWebHistory(),
  routes
});

router.beforeEach(async (to) => {
  if (to.path === '/login') {
    if (isAuthenticated() || await restoreSession()) {
      return '/';
    }
    return;
  }

  if (!isAuthenticated()) {
    const restored = await restoreSession();
    if (!restored) {
      return '/login';
    }
  }
});

export default router;

