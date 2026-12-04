// SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <QObject>
#include <QProcess>

class DesktopControls : public QObject {
  Q_OBJECT
  Q_PROPERTY(bool available READ available CONSTANT)
  Q_PROPERTY(QString error READ error NOTIFY changed)
public:
  using QObject::QObject;
  bool available() const { return qEnvironmentVariable("ELO_DESKTOP_CONTROLS") == "1"; }
  QString error() const { return error_; }
  Q_INVOKABLE void stop() { request("stop"); }
  Q_INVOKABLE void restart() { request("restart"); }
signals:
  void changed();
private:
  QString error_;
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
