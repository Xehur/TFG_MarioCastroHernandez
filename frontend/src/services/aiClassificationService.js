/**
 * Servicio de clasificación de tejido por IA contra el backend (Sprint 7).
 *
 * Cubre tanto el ámbito de imagen completa (`/images/{id}/ai-classification`)
 * como el de una región anotada (`/annotations/{id}/ai-classification`).
 *
 * Todas las peticiones usan LONG_REQUEST_TIMEOUT: si la clasificación no está
 * calculada, el backend la ejecuta dentro de la propia petición.
 */
import apiClient, { LONG_REQUEST_TIMEOUT } from './api';

export const aiClassificationService = {
  /** Estadísticas de la clasificación IA de la imagen (JSON). */
  getStats: async (imageId, { force = false } = {}) => {
    const response = await apiClient.get(`/images/${imageId}/ai-classification/stats`, {
      params: { force },
      timeout: LONG_REQUEST_TIMEOUT,
    });
    return response.data;
  },

  /** Object URL del PNG del mapa de clases IA de la imagen. */
  getMapObjectUrl: async (imageId, { force = false } = {}) => {
    const response = await apiClient.get(`/images/${imageId}/ai-classification`, {
      params: { force, _ts: Date.now() },
      responseType: 'blob',
      timeout: LONG_REQUEST_TIMEOUT,
    });
    return URL.createObjectURL(response.data);
  },

  /** Fuerza la (re)ejecución de la clasificación IA de la imagen. */
  analyze: async imageId => {
    const response = await apiClient.post(`/images/${imageId}/analyze/ai`, null, {
      timeout: LONG_REQUEST_TIMEOUT,
    });
    return response.data;
  },

  /** Estadísticas de la clasificación IA de una región anotada (JSON). */
  getAnnotationStats: async (annotationId, { force = false } = {}) => {
    const response = await apiClient.get(`/annotations/${annotationId}/ai-classification/stats`, {
      params: { force },
      timeout: LONG_REQUEST_TIMEOUT,
    });
    return response.data;
  },

  /** Fuerza la (re)ejecución de la clasificación IA de la región anotada. */
  analyzeAnnotation: async annotationId => {
    const response = await apiClient.post(`/annotations/${annotationId}/analyze/ai`, null, {
      timeout: LONG_REQUEST_TIMEOUT,
    });
    return response.data;
  },
};

export default aiClassificationService;
