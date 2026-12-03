import { Controller, Get } from '@nestjs/common';
import { AppService } from './app.service';
import { Public } from './auth/decorators/public.decorator';

@Controller()
export class AppController {
  constructor(private readonly appService: AppService) {}

  /** Healthcheck público (Railway lo usa para saber si el servicio está vivo). */
  @Public()
  @Get()
  getHello(): string {
    return this.appService.getHello();
  }

  /**
   * CU-43: heartbeat liviano para que la app verifique internet REAL
   * (no solo conexión al router). Lo usa el monitor de conectividad.
   */
  @Public()
  @Get('health')
  health(): { status: string; timestamp: string } {
    return { status: 'ok', timestamp: new Date().toISOString() };
  }
}
