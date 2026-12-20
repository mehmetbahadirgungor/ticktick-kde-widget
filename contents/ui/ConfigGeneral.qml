import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kcmutils as KCM
import org.kde.kirigami as Kirigami

KCM.SimpleKCM {
    id: page

    property alias cfg_refreshInterval: refreshSpin.value
    property alias cfg_daysAhead: daysSpin.value
    property alias cfg_showOverdue: overdueCheck.checked
    property alias cfg_maxPerGroup: maxSpin.value

    Kirigami.FormLayout {
        anchors.left: parent.left
        anchors.right: parent.right

        QQC2.SpinBox {
            id: refreshSpin
            Kirigami.FormData.label: i18n("Yenileme aralığı (saniye):")
            from: 30
            to: 3600
            stepSize: 30
            editable: true
        }

        QQC2.SpinBox {
            id: daysSpin
            Kirigami.FormData.label: i18n("Kaç gün ilerisi gösterilsin:")
            from: 1
            to: 13
            editable: true
        }

        QQC2.SpinBox {
            id: maxSpin
            Kirigami.FormData.label: i18n("Grup başına en fazla görev:")
            from: 1
            to: 50
            editable: true
        }

        QQC2.CheckBox {
            id: overdueCheck
            Kirigami.FormData.label: i18n("Geciken görevler:")
            text: i18n("Geciken görevleri göster")
        }

        Kirigami.Separator {
            Kirigami.FormData.isSection: true
        }

        QQC2.Label {
            Kirigami.FormData.label: i18n("API token:")
            text: i18n("Token, ~/.config/ticktick-widget/token dosyasında saklanır.")
            font: Kirigami.Theme.smallFont
            opacity: 0.8
            wrapMode: Text.Wrap
        }
    }
}
