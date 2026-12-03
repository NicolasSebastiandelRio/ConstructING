import { SetMetadata } from '@nestjs/common';

export const IS_PUBLIC_KEY = 'isPublic';

/**
 * Marca una ruta como pública (no requiere JWT).
 *
 * Por defecto **todas** las rutas exigen un token válido: el `JwtAuthGuard`
 * global solo deja pasar lo que esté decorado con `@Public()`.
 */
export const Public = () => SetMetadata(IS_PUBLIC_KEY, true);
