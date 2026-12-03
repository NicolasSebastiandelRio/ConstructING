import { Entity, Column, PrimaryGeneratedColumn, CreateDateColumn, DeleteDateColumn } from 'typeorm';

@Entity('usuarios') 
export class UserEntity {
  @PrimaryGeneratedColumn('uuid')
  id: string;

  @Column({ name: 'nombre_completo', length: 100, default: '' })
  nombre: string;

  @Column({ unique: true, length: 150 })
  email: string;

  @Column({ name: 'password_hash' })
  passwordHash: string;

  @Column({ length: 50 })
  role: string; 

  @CreateDateColumn({ name: 'created_at' })
  createdAt: Date;

  /**
   * CU-08 (RNF_S_03): marca de borrado lógico. Al estar poblada, el usuario
   * queda "Inactivo": TypeORM lo excluye de las consultas normales (login),
   * pero sus registros históricos y relaciones se conservan intactos.
   */
  @DeleteDateColumn({ name: 'deleted_at', nullable: true })
  deletedAt: Date | null;

  // `select: false`: el código de recuperación (CU-03) NUNCA sale en una
  // consulta normal. Antes se filtraba por `/users` y por relaciones anidadas
  // (p. ej. el `propietario` dentro de `/works`), y con ese código cualquiera
  // podía resetear la contraseña de otra cuenta. Para validarlo se pide
  // explícitamente con addSelect (ver resetPassword).
  @Column({ name: 'recovery_code', type: 'varchar', nullable: true, select: false })
  recoveryCode: string | null;
}