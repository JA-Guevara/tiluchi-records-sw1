"""Adaptador de almacenamiento S3 / MinIO con boto3 (producción / AWS)."""

from __future__ import annotations

import boto3
from botocore.client import Config
from botocore.exceptions import ClientError

from tiluchi.shared.domain.errores import NotFoundError
from tiluchi.shared.domain.tipos import MetadatosObjeto


class AlmacenamientoS3:
    def __init__(
        self,
        *,
        endpoint: str,
        public_endpoint: str,
        region: str,
        bucket: str,
        access_key: str,
        secret_key: str,
        force_path_style: bool = True,
    ) -> None:
        self._bucket = bucket
        cfg = Config(
            signature_version="s3v4",
            s3={"addressing_style": "path" if force_path_style else "auto"},
        )
        comun = {
            "region_name": region,
            "aws_access_key_id": access_key,
            "aws_secret_access_key": secret_key,
            "config": cfg,
        }
        self._interno = boto3.client("s3", endpoint_url=endpoint or None, **comun)
        self._publico = boto3.client(
            "s3", endpoint_url=public_endpoint or endpoint or None, **comun
        )

    def url_subida_firmada(
        self,
        clave_objeto: str,
        tipo_mime: str,
        tamano_max_bytes: int | None = None,
        expira_segundos: int = 900,
    ) -> str:
        params = {"Bucket": self._bucket, "Key": clave_objeto, "ContentType": tipo_mime}
        return self._publico.generate_presigned_url(
            "put_object", Params=params, ExpiresIn=expira_segundos
        )

    def url_descarga_firmada(
        self,
        clave_objeto: str,
        nombre_archivo: str,
        disposicion: str = "attachment",
        expira_segundos: int = 3600,
    ) -> str:
        seguro = nombre_archivo.replace("\r", "_").replace("\n", "_").replace('"', "_")
        return self._publico.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self._bucket,
                "Key": clave_objeto,
                "ResponseContentDisposition": f'{disposicion}; filename="{seguro}"',
            },
            ExpiresIn=expira_segundos,
        )

    def inspeccionar_objeto(self, clave_objeto: str) -> MetadatosObjeto:
        try:
            resp = self._interno.head_object(Bucket=self._bucket, Key=clave_objeto)
            return MetadatosObjeto(
                existe=True,
                tamano_bytes=int(resp.get("ContentLength", 0)),
                tipo_mime=resp.get("ContentType"),
            )
        except ClientError:
            return MetadatosObjeto(existe=False)

    def guardar_bytes(self, clave_objeto: str, contenido: bytes, tipo_mime: str) -> int:
        self._interno.put_object(
            Bucket=self._bucket,
            Key=clave_objeto,
            Body=contenido,
            ContentType=tipo_mime,
        )
        return len(contenido)

    def leer_bytes(self, clave_objeto: str) -> bytes:
        try:
            resp = self._interno.get_object(Bucket=self._bucket, Key=clave_objeto)
            return resp["Body"].read()
        except ClientError as exc:
            raise NotFoundError(f"Objeto S3 no encontrado: {clave_objeto}") from exc

    def eliminar_objeto(self, clave_objeto: str) -> None:
        try:
            self._interno.delete_object(Bucket=self._bucket, Key=clave_objeto)
        except ClientError:
            pass

    def eliminar_varios(self, claves_objeto: list[str]) -> None:
        if not claves_objeto:
            return
        for inicio in range(0, len(claves_objeto), 1000):
            lote = [{"Key": k} for k in claves_objeto[inicio : inicio + 1000]]
            try:
                self._interno.delete_objects(Bucket=self._bucket, Delete={"Objects": lote})
            except ClientError:
                for clave in claves_objeto[inicio : inicio + 1000]:
                    self.eliminar_objeto(clave)
