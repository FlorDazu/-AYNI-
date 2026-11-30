import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { mensajeDeError } from '../../../../core/http/error-api';
import type { Ubigeo } from '../../../../shared/models/models';
import { AuthService } from '../../../../core/auth/auth.service';
import { PublicService } from '../../../../core/services/public.service';
import { marcarCampoInvalido } from '../../../../shared/utils/formularios';
import { ToastService } from '../../../../core/services/toast.service';

/**
 * HU-06 · Cuenta de dirigenta + olla común en un solo paso
 * (POST /api/auth/registro-olla) con inicio de sesión automático.
 */
@Component({
  selector: 'app-registro',
  imports: [FormsModule, RouterLink],
  templateUrl: './registro.html',
})
export class Registro implements OnInit {
  private readonly auth = inject(AuthService);
  private readonly publico = inject(PublicService);
  private readonly router = inject(Router);
  private readonly toast = inject(ToastService);

  private ubigeos = signal<Ubigeo[]>([]);
  departamentos = signal<string[]>([]);
  provincias = signal<string[]>([]);
  distritos = signal<Ubigeo[]>([]);

  departamentoSel = '';
  provinciaSel = '';
  distritoSel = '';

  nombreCompleto = '';
  username = '';
  telefono = '';
  password = '';
  password2 = '';
  nombreOlla = '';
  direccion = '';
  referencia = '';

  cargando = signal(false);
  error = signal('');

  ngOnInit(): void {
    if (this.auth.usuario()) {
      this.router.navigate([this.auth.esAdmin() ? '/admin/ollas' : '/panel/mi-olla']);
      return;
    }
    this.publico.ubigeos().subscribe({
      next: (ubigeos) => {
        this.ubigeos.set(ubigeos);
        this.departamentos.set(
          [...new Set(ubigeos.map((u) => u.departamento))].sort((a, b) => a.localeCompare(b, 'es')),
        );
      },
      error: (err) => this.error.set(mensajeDeError(err)),
    });
  }

  alCambiarDepartamento(): void {
    this.provinciaSel = '';
    this.distritoSel = '';
    this.provincias.set(
      [...new Set(
        this.ubigeos()
          .filter((u) => u.departamento === this.departamentoSel)
          .map((u) => u.provincia),
      )].sort((a, b) => a.localeCompare(b, 'es')),
    );
    this.distritos.set([]);
  }

  alCambiarProvincia(): void {
    this.distritoSel = '';
    this.distritos.set(
      this.ubigeos().filter(
        (u) => u.departamento === this.departamentoSel && u.provincia === this.provinciaSel,
      ),
    );
  }

  enviar(): void {
    this.error.set('');

    // Validaciones espejo de backend/app/schemas.py (mensajes en español).
    if (this.nombreCompleto.trim().length < 3) {
      return this.invalido('El nombre completo debe tener al menos 3 caracteres.', 'nombre');
    }
    const usuario = this.username.trim().toLowerCase();
    if (usuario.length < 3 || usuario.includes(' ')) {
      return this.invalido('El usuario o correo no debe contener espacios y debe tener al menos 3 caracteres.', 'username');
    }
    if (usuario.includes('@') && !/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/.test(usuario)) {
      return this.invalido('El correo electrónico no tiene un formato válido (ejemplo: nombre@correo.com).', 'username');
    }
    const telefono = this.telefono.replace(/[\s\-()]/g, '');
    if (!/^\+?\d{6,15}$/.test(telefono)) {
      return this.invalido('El teléfono debe contener solo números (entre 6 y 15 dígitos), por ejemplo 987654321.', 'telefono');
    }
    if (this.password.length < 8 || !/[A-Za-z]/.test(this.password) || !/\d/.test(this.password)) {
      return this.invalido('La contraseña debe tener al menos 8 caracteres e incluir letras y números.', 'password');
    }
    if (this.password !== this.password2) {
      return this.invalido('Las contraseñas no coinciden.', 'password2');
    }
    if (this.nombreOlla.trim().length < 3) {
      return this.invalido('El nombre de la olla debe tener al menos 3 caracteres.', 'nombreOlla');
    }
    if (!this.distritoSel) {
      return this.invalido('Seleccione departamento, provincia y distrito de la olla.', !this.departamentoSel ? 'dep' : !this.provinciaSel ? 'prov' : 'dist');
    }
    if (this.direccion.trim().length < 5) {
      return this.invalido('La dirección de la olla debe tener al menos 5 caracteres.', 'direccion');
    }

    this.cargando.set(true);
    this.auth
      .registro({
        nombre_completo: this.nombreCompleto.trim(),
        username: usuario,
        telefono,
        password: this.password,
        nombre_olla: this.nombreOlla.trim(),
        id_ubigeo: Number(this.distritoSel),
        direccion: this.direccion.trim(),
        referencia: this.referencia.trim() || null,
      })
      .subscribe({
        next: (sesion) => {
          this.cargando.set(false);
          this.toast.exito(sesion.mensaje);
          this.router.navigate(['/panel/mi-olla']);
        },
        error: (err) => {
          this.cargando.set(false);
          this.invalido(mensajeDeError(err), null);
        },
      });
  }

  /** Muestra el error junto al botón, en un aviso flotante y resalta el campo con problema. */
  private invalido(mensaje: string, campo: string | null): void {
    this.error.set(mensaje);
    this.toast.error(mensaje);
    marcarCampoInvalido(campo);
  }
}
