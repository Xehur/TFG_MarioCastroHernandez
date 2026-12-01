/**
 * Servicio de la paleta de comandos contra el backend (Sprint 6, issue 36/40).
 */
import apiClient, { LONG_REQUEST_TIMEOUT } from './api';

export const commandService = {
  /** Lista los comandos disponibles, con filtro opcional de texto/categoría. */
  getCommands: async ({ q, category } = {}) => {
    const params = {};
    if (q) params.q = q;
    if (category) params.category = category;
    const response = await apiClient.get('/commands', { params });
    return response.data;
  },

  /**
   * Ejecuta un comando de servidor y devuelve su resultado. Usa el tiempo de
   * espera largo porque un comando puede lanzar un análisis completo con IA.
   */
  executeCommand: async (commandId, params = {}) => {
    const response = await apiClient.post(
      '/commands/execute',
      { command_id: commandId, params },
      { timeout: LONG_REQUEST_TIMEOUT }
    );
    return response.data;
  },
};

export default commandService;
