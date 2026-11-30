import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { mensajeDeError } from '../../../../core/http/error-api';
import type { OllaPublica, RespuestaOllaNueva, Ubigeo } from '../../../../shared/models/models';
import { PublicService } from '../../../../core/services/public.service';
import { marcarCampoInvalido } from '../../../../shared/utils/formularios';
import { ToastService } from '../../../../core/services/toast.service';

/** HU-04 · Registro directo de una nueva olla común, sin cuenta (201). */
@Component({
  selector: 'app-registro-publico',
  imports: [FormsModule, RouterLink],
  templateUrl: './registro-publico.html',
})
export class RegistroPublico implements OnInit {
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

  nombre = '';
  direccion = '';
  telefono = '';
  referencia = '';
  beneficiarios = 0;

  cargando = signal(false);
  error = signal('');
  creada = signal<RespuestaOllaNueva | null>(null);

  ngOnInit(): void {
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
      this.unicos(
        this.ubigeos()
          .filter((u) => u.departamento === this.departamentoSel)
          .map((u) => u.provincia),
      ),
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

    if (this.nombre.trim().length < 3) {
      return this.invalido('El nombre de la olla debe tener al menos 3 caracteres.', 'nombre');
    }
    if (!this.distritoSel) {
      return this.invalido('Seleccione departamento, provincia y distrito de la olla.', !this.departamentoSel ? 'dep' : !this.provinciaSel ? 'prov' : 'dist');
    }
    if (this.direccion.trim().length < 5) {
      return this.invalido('La dirección debe tener al menos 5 caracteres.', 'direccion');
    }
    const telefono = this.telefono.replace(/[\s\-()]/g, '');
    if (!/^\+?\d{6,15}$/.test(telefono)) {
      return this.invalido('El teléfono debe contener solo números (entre 6 y 15 dígitos), por ejemplo 987654321.', 'telefono');
    }
    if (this.beneficiarios < 0) {
      return this.invalido('La cantidad de beneficiarias(os) no puede ser negativa.', 'beneficiarios');
    }

    this.cargando.set(true);
    this.publico
      .registrar({
        nombre: this.nombre.trim(),
        id_ubigeo: Number(this.distritoSel),
        direccion: this.direccion.trim(),
        telefono,
        referencia: this.referencia.trim() || null,
        beneficiarios: this.beneficiarios,
      })
      .subscribe({
        next: (respuesta) => {
          this.cargando.set(false);
          this.creada.set(respuesta);
          this.toast.exito(respuesta.mensaje);
        },
        error: (err) => {
          this.cargando.set(false);
          this.invalido(mensajeDeError(err), null);
        },
      });
  }

  reiniciar(): void {
    this.creada.set(null);
    this.nombre = '';
    this.direccion = '';
    this.telefono = '';
    this.referencia = '';
    this.beneficiarios = 0;
    this.departamentoSel = '';
    this.provinciaSel = '';
    this.distritoSel = '';
    this.provincias.set([]);
    this.distritos.set([]);
  }

  verFicha(olla: OllaPublica): void {
    this.router.navigate(['/ollas', olla.id_olla]);
  }

  private unicos(valores: string[]): string[] {
    return [...new Set(valores)].sort((a, b) => a.localeCompare(b, 'es'));
  }

  /** Muestra el error junto al botón, en un aviso flotante y resalta el campo con problema. */
  private invalido(mensaje: string, campo: string | null): void {
    this.error.set(mensaje);
    this.toast.error(mensaje);
    marcarCampoInvalido(campo);
  }
}
