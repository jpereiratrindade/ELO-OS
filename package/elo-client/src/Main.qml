// SPDX-License-Identifier: GPL-3.0-only
import QtQuick
import Elo.Media 1.0
import "MorfoTheme.js" as Theme

Window {
    id: window
    visible: true
    width: 1024
    height: 640
    minimumWidth: 640
    minimumHeight: 480
    color: Theme.background
    readonly property var perception: typeof perceptionModel === "undefined" ? null : perceptionModel
    readonly property string uiFont: Qt.fontFamilies().indexOf("Plus Jakarta Sans") >= 0
                                     ? "Plus Jakarta Sans" : "DejaVu Sans"
    readonly property bool showcase: clientModel.autoplay &&
        (clientModel.imageSource.length > 0 || clientModel.mediaKind === "video")
    title: "ELO — experiências"
    property bool contentReady: (!pageImage.visible || pageImage.status === Image.Ready) && mediaPlayer.ready

    Rectangle {
        id: desktopPanel
        objectName: "desktopPanel"
        property bool settingsOnly: typeof desktopSettingsOpen !== "undefined" && desktopSettingsOpen
        property bool expanded: settingsOnly
        property int selectedMinutes: 5
        visible: typeof desktopControls !== "undefined" && desktopControls.available
        z: 100
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        anchors.margins: 12
        width: 328
        height: (expanded ? (settingsOnly ? 336 : 392) : 120) + (desktopError.text.length ? 80 : 0)
        color: Theme.background
        radius: 8
        border.color: Theme.line
        Row {
            visible: !desktopPanel.settingsOnly
            anchors.top: parent.top
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.topMargin: 8
            spacing: 8
            LocalButton { label: "Reiniciar ELO"; onActivated: desktopControls.restart() }
            LocalButton { label: "Encerrar ELO"; onActivated: desktopControls.stop() }
        }
        LocalButton {
            visible: !desktopPanel.settingsOnly && typeof desktopControls !== "undefined" && desktopControls.ambientInstalled
            x: 8
            y: 64
            width: 312
            label: desktopPanel.expanded ? "Ocultar configurações" : "Proteção de tela"
            onActivated: desktopPanel.expanded = !desktopPanel.expanded
        }
        Connections {
            target: typeof desktopControls === "undefined" ? null : desktopControls
            function onChanged() { desktopPanel.selectedMinutes = Math.max(1, Math.ceil(desktopControls.idleSeconds / 60)) }
        }
        Column {
            visible: desktopPanel.expanded
            x: 8
            y: desktopPanel.settingsOnly ? 8 : 120
            width: 312
            spacing: 8
            Text {
                text: "Proteção de tela ELO"
                font.family: window.uiFont
                font.pixelSize: 20
                color: Theme.navy
            }
            Text {
                objectName: "ambientStatus"
                text: typeof desktopControls === "undefined" ? "" : desktopControls.busy ? "Aplicando…" : desktopControls.ambientEnabled ? "Ativada" : "Desativada"
                color: Theme.navy
                font.family: window.uiFont
            }
            Text {
                text: "Iniciar após " + desktopPanel.selectedMinutes + " min sem uso"
                color: Theme.navy
                font.family: window.uiFont
            }
            Row {
                spacing: 8
                LocalButton { label: "− 1 min"; enabled: desktopPanel.selectedMinutes > 1; onActivated: desktopPanel.selectedMinutes-- }
                LocalButton { label: "+ 1 min"; enabled: desktopPanel.selectedMinutes < 1440; onActivated: desktopPanel.selectedMinutes++ }
            }
            Row {
                spacing: 8
                LocalButton {
                    objectName: "ambientEnable"
                    label: "Ativar / aplicar"
                    enabled: typeof desktopControls !== "undefined" && !desktopControls.busy
                    onActivated: desktopControls.configureAmbient(true, desktopPanel.selectedMinutes * 60)
                }
                LocalButton {
                    objectName: "ambientDisable"
                    label: "Desativar"
                    enabled: typeof desktopControls !== "undefined" && !desktopControls.busy
                    onActivated: desktopControls.configureAmbient(false, desktopPanel.selectedMinutes * 60)
                }
            }
            Text {
                width: 312
                text: "Sem som. Sai ao usar mouse ou teclado. Mantém o bloqueio de tela. Encerre o ELO manual para iniciar a espera."
                wrapMode: Text.WordWrap
                color: Theme.navy
                font.family: window.uiFont
            }
            LocalButton {
                visible: desktopPanel.settingsOnly
                width: 312
                label: "Fechar configurações"
                onActivated: window.close()
            }
        }
        Text {
            id: desktopError
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.margins: 8
            text: typeof desktopControls !== "undefined" ? desktopControls.error : ""
            wrapMode: Text.WordWrap
            color: Theme.navy
        }
    }

    Connections {
        target: window
        function onContentReadyChanged() { Qt.callLater(experience.scheduleScroll) }
    }

    component LocalButton: Rectangle {
        property string label
        property bool primary: false
        signal activated()
        width: 150
        height: 48
        radius: 8
        color: primary ? Theme.blue : Theme.surface
        border.width: activeFocus ? 3 : 1
        border.color: activeFocus ? Theme.focus : primary ? Theme.blue : Theme.line
        activeFocusOnTab: enabled
        opacity: enabled ? 1 : 0.45
        Accessible.role: Accessible.Button
        Accessible.name: label
        Accessible.onPressAction: if (enabled) activated()
        Keys.onSpacePressed: activated()
        Keys.onReturnPressed: activated()
        Text {
            anchors.centerIn: parent
            text: parent.label
            width: parent.width - 20
            wrapMode: Text.WordWrap
            horizontalAlignment: Text.AlignHCenter
            color: parent.primary ? Theme.surface : Theme.navy
            font.family: window.uiFont
            font.pixelSize: 17
        }
        MouseArea {
            anchors.fill: parent
            onClicked: { parent.forceActiveFocus(); parent.activated() }
        }
    }

    Item {
        id: content
        anchors.fill: parent
        anchors.margins: window.showcase ? 8 : Math.max(12, Math.min(24, window.width * 0.02))
        focus: true
        Keys.onRightPressed: clientModel.next()
        Keys.onLeftPressed: clientModel.previous()
        Keys.onPressed: event => {
            if (event.key === Qt.Key_Home) {
                clientModel.reset()
                event.accepted = true
            }
        }

        Row {
            id: header
            visible: !window.showcase
            spacing: 16
            Text { text: "ELO"; font.family: window.uiFont; color: Theme.navy; font.pixelSize: 27; font.bold: true }
            Text { text: "ELO/OS · experiências"; font.family: window.uiFont; color: Theme.muted; font.pixelSize: 17; anchors.verticalCenter: parent.verticalCenter }
        }
        Rectangle {
            id: cameraPreview
            objectName: "cameraPreview"
            visible: window.perception !== null
            anchors.top: parent.top
            anchors.right: parent.right
            width: 120
            height: 80
            radius: 8
            color: "#020617"
            border.width: 2
            border.color: window.perception && window.perception.attention ? "#34d399"
                          : window.perception && window.perception.facePresent ? "#38bdf8" : Theme.muted
            clip: true
            Image {
                objectName: "cameraPreviewImage"
                anchors.fill: parent
                anchors.margins: 2
                source: window.perception && window.perception.previewRevision > 0
                        ? "image://camera/live?" + window.perception.previewRevision : ""
                visible: window.perception && window.perception.operational && window.perception.previewRevision > 0
                cache: false
                fillMode: Image.PreserveAspectFit
                Accessible.name: "Prévia local da câmera com detecção de rosto"
            }
            Text {
                anchors.centerIn: parent
                visible: !window.perception || !window.perception.operational
                text: "Câmera inativa"
                color: "white"
                font.pixelSize: 12
            }
            Rectangle {
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
                height: 22
                color: "#cc020617"
                Text {
                    objectName: "cameraPreviewStatus"
                    anchors.centerIn: parent
                    color: "white"
                    font.pixelSize: 10
                    text: !window.perception || !window.perception.operational ? "Sensor inativo"
                          : window.perception.hasProfile ? "Visita confirmada"
                          : window.perception.hasCandidate ? "Confirmar visita?"
                          : window.perception.attention ? "Rosto orientado"
                          : window.perception.facePresent ? "Rosto detectado" : "Aguardando rosto"
                }
            }
        }
        Rectangle {
            id: contentCard
            objectName: "contentCard"
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: header.top
            anchors.topMargin: Math.max(cameraPreview.visible ? cameraPreview.height : 0,
                                        header.visible ? header.height + perceptionStatus.implicitHeight + 4 : 0) + (window.showcase ? 4 : 8)
            anchors.bottom: actions.visible ? actions.top : mediaControls.visible ? mediaControls.top : footer.top
            anchors.bottomMargin: 8
            color: Theme.surface
            radius: 13
            border.color: Theme.line
        }
        Item {
            id: presentation
            objectName: "presentationViewport"
            anchors.fill: contentCard
            anchors.margins: window.showcase ? 8 : window.width < 800 ? 12 : 16
            readonly property bool hasVisual: pageImage.visible || mediaPlayer.visible
            readonly property bool captions: clientModel.autoplay
            readonly property real captionFontSize: Math.min(32, Math.max(24, window.height / 30))
            readonly property real titleFontSize: Math.round(captionFontSize * 0.7)
            readonly property real captionReserve: captions && hasVisual ? captionFontSize * 3.2 + 8
                : captionFontSize * 1.6 + titleFontSize * 1.5 + 4
                + (captions ? 0 : 24)
            readonly property real controlsReserve: window.showcase && desktopPanel.visible && window.width < 1000
                ? desktopPanel.height + 12 : 0
            readonly property real visualHeight: hasVisual ? Math.max(0, height - captionReserve - controlsReserve - 10) : 0
            property var phrases: []
            property int phraseIndex: 0
            property int longestPhraseWords: 0
            readonly property real phraseDuration: Math.max(2500, longestPhraseWords * 333,
                Math.max(clientModel.exposureSeconds * 1000, mediaPlayer.duration) / Math.max(1, phrases.length)) / 1.1
            onPhraseDurationChanged: Qt.callLater(syncCaptionDuration)
            property string currentPage: clientModel.exposureCycle + "|" + clientModel.pageNumber + "|" + clientModel.title + "|" + clientModel.body
            onCurrentPageChanged: Qt.callLater(rebuildCaptions)
            onHasVisualChanged: Qt.callLater(rebuildCaptions)
            onWidthChanged: Qt.callLater(rebuildCaptions)
            onHeightChanged: Qt.callLater(rebuildCaptions)
            function rebuildCaptions() {
                phraseIndex = -1
                var result = []
                var sentences = clientModel.body.match(/[^\n]+?(?:[.!?]+(?=\s|$)|$)/gm) || []
                // Preserve every word; split oversized sentences to fit the caption area.
                for (var i = 0; i < sentences.length; ++i) {
                    var words = sentences[i].trim().split(/\s+/)
                    var chunk = ""
                    for (var j = 0; j < words.length; ++j) {
                        var candidate = chunk ? chunk + " " + words[j] : words[j]
                        captionMeasure.text = candidate
                        captionMeasure.forceLayout()
                        if (chunk && captionMeasure.contentHeight > captionBody.height - 2) {
                            result.push(chunk)
                            chunk = words[j]
                        } else chunk = candidate
                    }
                    if (chunk) result.push(chunk)
                }
                phrases = result
                var longest = 0
                for (var k = 0; k < result.length; ++k)
                    longest = Math.max(longest, result[k].split(/\s+/).length)
                longestPhraseWords = longest
                phraseIndex = 0
                syncCaptionDuration()
                experience.scheduleScroll()
            }
            function syncCaptionDuration() {
                clientModel.setCaptionDuration(captions ? phrases.length * phraseDuration : 0)
            }
            Timer {
                id: phraseTimer
                interval: 100
                repeat: true
                running: presentation.captions && window.contentReady && clientModel.playbackAllowed
                         && presentation.phraseIndex >= 0
                         && presentation.phraseIndex + 1 < presentation.phrases.length
                onTriggered: presentation.phraseIndex = Math.min(presentation.phrases.length - 1,
                    Math.floor(clientModel.exposureElapsed() / presentation.phraseDuration))
            }
            Image {
                id: pageImage
                objectName: "pageImage"
                visible: clientModel.imageSource.length > 0
                source: clientModel.imageSource
                width: parent.width
                height: presentation.visualHeight
                sourceSize.width: Math.ceil(width * Screen.devicePixelRatio)
                sourceSize.height: Math.ceil(height * Screen.devicePixelRatio)
                fillMode: Image.PreserveAspectFit
                cache: false
                Accessible.name: clientModel.imageAlt
            }
            MediaSurface {
                id: mediaPlayer
                objectName: "mediaPlayer"
                muted: typeof ambientMode !== "undefined" && ambientMode
                property string playbackKey: clientModel.exposureCycle + "|" + clientModel.pageNumber + "|" + clientModel.mediaSource
                onPlaybackKeyChanged: Qt.callLater(function() { mediaPlayer.restart() })
                onProgressChanged: clientModel.setMediaDuration(duration)
                kind: clientModel.mediaKind
                source: clientModel.mediaSource
                active: clientModel.playbackAllowed
                width: parent.width
                height: presentation.visualHeight
                visible: clientModel.mediaKind === "video" && clientModel.mediaSource.length > 0
            }
            Text {
                id: captionMeasure
                visible: false
                width: captionBody.width
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                font: captionBody.font
                lineHeight: captionBody.lineHeight
            }
            Flickable {
                id: experience
                objectName: "experienceScroll"
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.top: parent.top
                anchors.topMargin: presentation.hasVisual ? presentation.visualHeight + 10 : 0
                anchors.bottom: parent.bottom
                anchors.bottomMargin: presentation.controlsReserve
                clip: true
                interactive: !presentation.captions
                contentWidth: width
                contentHeight: presentation.captions ? height : contentColumn.implicitHeight
                function scheduleScroll() { contentY = 0 }
                boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: contentColumn
                    anchors.horizontalCenter: parent.horizontalCenter
                    width: Math.max(1, experience.width - (window.showcase && desktopPanel.visible && window.width >= 1000
                        ? 2 * (desktopPanel.width + 12) : 0))
                    spacing: presentation.hasVisual ? 4 : 12
                    Text {
                        objectName: "pageCounter"
                        visible: !clientModel.autoplay
                        text: clientModel.pageCount > 0 ? clientModel.pageNumber + " / " + clientModel.pageCount : "Sem conteúdo local"
                        color: Theme.teal
                        font.family: window.uiFont
                        font.pixelSize: 12
                    }
                    Text {
                        id: captionTitle
                        objectName: "pageTitle"
                        visible: !window.showcase
                        textFormat: Text.PlainText
                        text: clientModel.title
                        width: parent.width
                        height: !visible ? 0 : presentation.captions ? Math.min(implicitHeight, experience.height * 0.3) : implicitHeight
                        fontSizeMode: Text.Fit
                        minimumPixelSize: 10
                        wrapMode: Text.Wrap
                        color: Theme.navy
                        font.family: window.uiFont
                        font.pixelSize: presentation.hasVisual ? presentation.titleFontSize : window.width < 800 ? 30 : 42
                        font.bold: true
                        horizontalAlignment: presentation.hasVisual ? Text.AlignHCenter : Text.AlignLeft
                    }
                    Text {
                        id: captionBody
                        objectName: "pageBody"
                        onWidthChanged: Qt.callLater(presentation.rebuildCaptions)
                        onHeightChanged: Qt.callLater(presentation.rebuildCaptions)
                        onFontChanged: Qt.callLater(presentation.rebuildCaptions)
                        textFormat: Text.PlainText
                        text: presentation.captions ? (presentation.phrases[presentation.phraseIndex] || "") : clientModel.body
                        width: parent.width
                        height: presentation.captions ? Math.max(1, experience.height - captionTitle.height - contentColumn.spacing) : implicitHeight
                        wrapMode: Text.Wrap
                        color: presentation.hasVisual ? "#334155" : Theme.ink
                        font.family: window.uiFont
                        font.pixelSize: presentation.hasVisual ? presentation.captionFontSize : window.width < 800 ? 19 : 21
                        lineHeight: 1.2
                        horizontalAlignment: presentation.hasVisual ? Text.AlignHCenter : Text.AlignLeft
                    }
                    LocalButton {
                        objectName: "revealButton"
                        label: "Revelar"
                        primary: true
                        visible: clientModel.canReveal
                        enabled: clientModel.canReveal
                        onActivated: clientModel.reveal()
                    }
                }
            }
        }
        Rectangle {
            anchors.right: contentCard.right
            anchors.top: contentCard.top
            anchors.bottom: contentCard.bottom
            anchors.margins: 8
            width: 4
            radius: 2
            visible: experience.contentHeight > experience.height
            color: Theme.line
            Rectangle {
                width: parent.width
                height: Math.max(12, experience.visibleArea.heightRatio * parent.height)
                y: experience.visibleArea.yPosition * parent.height
                color: Theme.muted
                radius: 2
            }
        }
        Text {
            visible: mediaPlayer.error.length > 0
            text: "Mídia indisponível · " + mediaPlayer.error
            anchors.bottom: contentCard.bottom
            anchors.horizontalCenter: contentCard.horizontalCenter
            color: Theme.navy
            width: contentCard.width - 48
            wrapMode: Text.WordWrap
        }
        Text {
            id: perceptionStatus
            visible: !window.showcase || cameraPreview.visible
            anchors.top: header.bottom
            anchors.topMargin: 4
            width: parent.width - (cameraPreview.visible ? cameraPreview.width + 16 : 0)
            text: window.perception ? window.perception.status : ""
            color: Theme.muted
            font.family: window.uiFont
            font.pixelSize: 12
            wrapMode: Text.WordWrap
        }
        Row {
            id: mediaControls
            anchors.left: parent.left
            anchors.bottom: footer.top
            anchors.bottomMargin: visible ? 8 : 0
            spacing: 8
            visible: !(typeof ambientMode !== "undefined" && ambientMode) && (clientModel.mediaSource.length > 0 || (window.perception && window.perception.operational && window.perception.recognitionAvailable))
            LocalButton {
                visible: clientModel.mediaSource.length > 0
                label: mediaPlayer.muted ? "Ativar som" : "Silenciar"
                onActivated: mediaPlayer.muted = !mediaPlayer.muted
            }
            LocalButton {
                visible: window.perception && window.perception.operational && window.perception.recognitionAvailable
                label: window.perception && window.perception.authorized ? "Parar reconhecimento" : "Reconhecer visitas"
                onActivated: window.perception.setAuthorized(!window.perception.authorized)
            }
            LocalButton {
                visible: window.perception && window.perception.canEnroll
                label: "Lembrar visita"
                onActivated: window.perception.enroll()
            }
            LocalButton {
                visible: window.perception && window.perception.hasCandidate
                label: window.perception && window.perception.resumePage > 0 ? "Retomar visita" : "Confirmar visita"
                onActivated: { clientModel.resumePage(window.perception.resumePage); window.perception.confirmIdentity() }
            }
            LocalButton {
                visible: window.perception && window.perception.hasProfile
                label: "Apagar cadastro"
                onActivated: window.perception.forget()
            }
        }
        Row {
            id: actions
            visible: !clientModel.autoplay
            anchors.left: parent.left
            anchors.bottom: mediaControls.visible ? mediaControls.top : footer.top
            anchors.bottomMargin: 8
            spacing: 12
            LocalButton { objectName: "previousButton"; label: "Voltar"; enabled: clientModel.canPrevious; onActivated: clientModel.previous() }
            LocalButton {
                objectName: "resetButton"
                label: clientModel.canRetry ? "Tentar novamente" : "Recomeçar"
                enabled: clientModel.canRetry || (clientModel.pageCount > 0 && clientModel.error.length === 0)
                onActivated: clientModel.canRetry ? clientModel.retry() : clientModel.reset()
            }
            LocalButton { objectName: "nextButton"; primary: true; label: "Continuar"; enabled: clientModel.canNext; onActivated: clientModel.next() }
        }
        Text {
            id: footer
            anchors.right: parent.right
            wrapMode: Text.WordWrap
            textFormat: Text.PlainText
            anchors.left: parent.left
            anchors.bottom: parent.bottom
            text: (clientModel.autoplay ? "ELO · " + clientModel.pageNumber + " / " + clientModel.pageCount + " · " + clientModel.exposureSeconds + " s" : clientModel.state + " · " + clientModel.fixtureLabel + "\n" + clientModel.connectivity + (clientModel.contentUpdate.length > 0 ? "\n" + clientModel.contentUpdate : "") + "\nNo seu tempo. Sem conexão necessária.") + (window.showcase ? "" : "\nSimples, leve. Sempre pronto. Sempre incompleto!")
            color: Theme.muted
            font.family: window.uiFont
            font.pixelSize: 12
        }
    }
}
