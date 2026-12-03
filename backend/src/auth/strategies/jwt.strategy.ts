import { Injectable } from '@nestjs/common';
import { ConfigService } from '@nestjs/config';
import { PassportStrategy } from '@nestjs/passport';
import { ExtractJwt, Strategy } from 'passport-jwt';

/// Payload que firma `AuthService` al iniciar sesión.
export interface JwtPayload {
  sub: string;
  email: string;
  role: string;
}

/**
 * Estrategia JWT (CU-05).
 *
 * El secreto es **obligatorio**: si `JWT_SECRET` no está definido (o es
 * demasiado corto) la aplicación no arranca. Antes existía el fallback
 * `'super-secret-key'` escrito en el código y versionado en el repositorio, lo
 * que permitía a cualquiera firmar tokens válidos para cualquier usuario.
 */
@Injectable()
export class JwtStrategy extends PassportStrategy(Strategy, 'jwt') {
  constructor(config: ConfigService) {
    const secret = config.get<string>('JWT_SECRET');
    if (!secret || secret.trim().length < 16) {
      throw new Error(
        'JWT_SECRET no configurado o demasiado corto (mínimo 16 caracteres). ' +
          'Definilo en el entorno; no existe valor por defecto para evitar ' +
          'secretos públicos en el repositorio.',
      );
    }
    super({
      jwtFromRequest: ExtractJwt.fromAuthHeaderAsBearerToken(),
      ignoreExpiration: false,
      secretOrKey: secret,
    });
  }

  async validate(payload: JwtPayload) {
    return {
      userId: payload.sub,
      email: payload.email,
      role: payload.role,
    };
  }
}
