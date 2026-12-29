from __future__ import annotations

from typing import Optional, Dict, Any, List
from datetime import datetime
from sqlalchemy import String, Integer, DateTime, Float, JSON, ForeignKey, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.database import Base

class ModelVersion(Base):
    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_name: Mapped[Optional[str]] = mapped_column(String(100))
    version: Mapped[Optional[str]] = mapped_column(String(50))
    model_type: Mapped[Optional[str]] = mapped_column(String(50))
    features: Mapped[List[str]] = mapped_column(JSON, default=list)
    hyperparameters: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    training_dataset_version: Mapped[Optional[str]] = mapped_column(String(100))
    training_samples: Mapped[Optional[int]] = mapped_column(Integer)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_champion: Mapped[bool] = mapped_column(Boolean, default=False)
    metrics_summary: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    model_path: Mapped[Optional[str]] = mapped_column(String(500))

class ModelMetrics(Base):
    __tablename__ = "model_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_version_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("model_versions.id"))
    metric_name: Mapped[Optional[str]] = mapped_column(String(100))
    metric_value: Mapped[Optional[float]] = mapped_column(Float)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    dataset_info: Mapped[Optional[str]] = mapped_column(String(255))

class FeatureStats(Base):
    __tablename__ = "feature_stats"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_version_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("model_versions.id"))
    feature_name: Mapped[Optional[str]] = mapped_column(String(100))
    mean_val: Mapped[Optional[float]] = mapped_column(Float)
    std_val: Mapped[Optional[float]] = mapped_column(Float)
    min_val: Mapped[Optional[float]] = mapped_column(Float)
    max_val: Mapped[Optional[float]] = mapped_column(Float)
    p25: Mapped[Optional[float]] = mapped_column(Float)
    p50: Mapped[Optional[float]] = mapped_column(Float)
    p75: Mapped[Optional[float]] = mapped_column(Float)
    distribution: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class DriftReport(Base):
    __tablename__ = "drift_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_version_id: Mapped[Optional[int]] = mapped_column(Integer, ForeignKey("model_versions.id"))
    feature_name: Mapped[Optional[str]] = mapped_column(String(100))
    psi_value: Mapped[Optional[float]] = mapped_column(Float)
    drift_detected: Mapped[bool] = mapped_column(Boolean, default=False)
    baseline_stats: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    current_stats: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON)
    report_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

class ThreatIndicator(Base):
    __tablename__ = "threat_indicators"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    indicator_type: Mapped[Optional[str]] = mapped_column(String(50))
    indicator_value: Mapped[Optional[str]] = mapped_column(String(500))
    threat_type: Mapped[Optional[str]] = mapped_column(String(100))
    confidence: Mapped[Optional[float]] = mapped_column(Float)
    source: Mapped[Optional[str]] = mapped_column(String(100))
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
