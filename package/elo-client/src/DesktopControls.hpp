// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <QObject>
#include <QProcess>
#include <QDir>
#include <QFile>
#include <QJsonDocument>
#include <QJsonObject>

class DesktopControls : public QObject {
  Q_OBJECT
  Q_PROPERTY(bool available READ available CONSTANT)
  Q_PROPERTY(QString error READ error NOTIFY changed)
  Q_PROPERTY(bool ambientInstalled READ ambientInstalled CONSTANT)
  Q_PROPERTY(bool ambientEnabled READ ambientEnabled NOTIFY changed)
  Q_PROPERTY(int idleSeconds READ idleSeconds NOTIFY changed)
  Q_PROPERTY(bool busy READ busy NOTIFY changed)
public:
  explicit DesktopControls(QObject* parent = nullptr) : QObject(parent) {
    if (ambientInstalled()) ambientCommand({"status"});
  }
  bool available() const {
    const auto control = qEnvironmentVariable("ELO_DESKTOP_CONTROLS");
    return control == "1" || (control != "0" && ambientInstalled());
  }
  bool ambientInstalled() const { return QFile::exists(ambientScript()); }
  bool ambientEnabled() const { return ambientEnabled_; }
  int idleSeconds() const { return idleSeconds_; }
  bool busy() const { return busy_; }
  QString error() const { return error_; }
  Q_INVOKABLE void configureAmbient(bool enabled, int seconds) {
    if (!available() || busy_ || seconds < 1 || seconds > 86400) return;
    ambientCommand(enabled ? QStringList{"enable", "--idle-seconds", QString::number(seconds)} : QStringList{"disable"});
  }
  Q_INVOKABLE void stop() { request("stop"); }
  Q_INVOKABLE void restart() { request("restart"); }
signals:
  void changed();
private:
  QString error_;
  bool ambientEnabled_ = false;
  int idleSeconds_ = 300;
  bool busy_ = false;
  static QString ambientScript() { return QDir::homePath() + "/.local/share/elo-ambient/elo-ambient.py"; }
  void ambientCommand(const QStringList& arguments) {
    busy_ = true;
    error_.clear();
    emit changed();
    auto* process = new QProcess(this);
    connect(process, &QProcess::errorOccurred, this, [this, process] {
      busy_ = false;
      error_ = "Não foi possível configurar o modo ambiente: " + process->errorString();
      emit changed();
      process->deleteLater();
    });
    connect(process, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this,
            [this, process](int code, QProcess::ExitStatus status) {
      busy_ = false;
      const auto document = QJsonDocument::fromJson(process->readAllStandardOutput());
      if (code != 0 || status != QProcess::NormalExit || !document.isObject()) {
        error_ = "Não foi possível configurar o modo ambiente: " + QString::fromUtf8(process->readAllStandardError());
      } else {
        ambientEnabled_ = document.object().value("enabled").toBool();
        idleSeconds_ = document.object().value("idle_seconds").toInt(300);
      }
      emit changed();
      process->deleteLater();
    });
    process->start("/usr/bin/python3", QStringList{ambientScript()} + arguments);
  }
  void request(const QString& action) {
    if (!available()) return;
    auto* process = new QProcess(this);
    connect(process, &QProcess::errorOccurred, this, [this, process] {
      error_ = "Não foi possível controlar o ELO: " + process->errorString();
      emit changed();
      process->deleteLater();
    });
    connect(process, qOverload<int, QProcess::ExitStatus>(&QProcess::finished), this,
            [this, process](int code, QProcess::ExitStatus status) {
      if (code != 0 || status != QProcess::NormalExit) {
        error_ = "Não foi possível controlar o ELO: " + QString::fromUtf8(process->readAllStandardError());
        emit changed();
      }
      process->deleteLater();
    });
    process->start("systemctl", {"--user", "--no-block", action, "elo-client.service"});
  }
};
