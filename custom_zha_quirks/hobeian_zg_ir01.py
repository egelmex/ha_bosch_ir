"""Custom ZHA quirk for the HOBEIAN ZG-IR01 Zigbee IR blaster (with temp/humidity).

Reuses the Zosung IR clusters from the upstream TS1201 quirk
(zhaquirks.tuya.ts1201), adds a signature for this model, and works around
the firmware always requesting IR send chunks with seq=0.

Updated for zha-quirks 2.4.x (HA 2026.11), where the outgoing message lives in
the transmit cluster's `pending_send` instead of the device's `ir_msg_to_send`.
"""

from zigpy.profiles import zha
from zigpy.zcl.clusters.general import (
    Basic,
    Groups,
    Identify,
    OnOff,
    PowerConfiguration,
    Scenes,
)
from zigpy.zcl.clusters.measurement import RelativeHumidity, TemperatureMeasurement

from zhaquirks.const import (
    DEVICE_TYPE,
    ENDPOINTS,
    INPUT_CLUSTERS,
    MODELS_INFO,
    OUTPUT_CLUSTERS,
    PROFILE_ID,
)
from zhaquirks.tuya.ts1201 import ZosungIRBlaster, ZosungIRControl, ZosungIRTransmit

TUYA_MCU_CLUSTER = 0xEF00


class HobeianIRTransmit(ZosungIRTransmit):
    """ZG-IR01 transmit cluster.

    This firmware does not echo the sequence number it was given: it always
    requests chunks of the outgoing IR message (frame 0x02), and confirms it
    (frame 0x04), with seq=0. Re-key the in-flight send to the seq the device
    uses so the upstream logic can serve and confirm it.
    """

    def handle_cluster_request(self, hdr, args, *, dst_addressing=None):
        """Handle a cluster request."""
        pending = self.pending_send
        if (
            pending is not None
            and hdr.command_id
            in (
                self.ServerCommandDefs.receive_ir_frame_02.id,
                self.ServerCommandDefs.receive_ir_frame_04.id,
            )
            and args.seq != pending.seq
        ):
            # Same message and futures, just under the device's seq.
            self.pending_send = pending._replace(seq=args.seq)
        return super().handle_cluster_request(
            hdr, args, dst_addressing=dst_addressing
        )


class HobeianZGIR01(ZosungIRBlaster):
    """HOBEIAN ZG-IR01 IR blaster."""

    signature = {
        MODELS_INFO: [("HOBEIAN", "ZG-IR01")],
        ENDPOINTS: {
            1: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.ON_OFF_LIGHT,  # 0x0100
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    PowerConfiguration.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Scenes.cluster_id,
                    OnOff.cluster_id,
                    TemperatureMeasurement.cluster_id,
                    RelativeHumidity.cluster_id,
                    ZosungIRControl.cluster_id,  # 0xE004
                    ZosungIRTransmit.cluster_id,  # 0xED00
                    TUYA_MCU_CLUSTER,
                ],
                OUTPUT_CLUSTERS: [Identify.cluster_id],
            },
        },
    }

    replacement = {
        ENDPOINTS: {
            1: {
                PROFILE_ID: zha.PROFILE_ID,
                DEVICE_TYPE: zha.DeviceType.ON_OFF_LIGHT,
                INPUT_CLUSTERS: [
                    Basic.cluster_id,
                    PowerConfiguration.cluster_id,
                    Identify.cluster_id,
                    Groups.cluster_id,
                    Scenes.cluster_id,
                    OnOff.cluster_id,
                    TemperatureMeasurement.cluster_id,
                    RelativeHumidity.cluster_id,
                    ZosungIRControl,
                    HobeianIRTransmit,
                    TUYA_MCU_CLUSTER,
                ],
                OUTPUT_CLUSTERS: [Identify.cluster_id],
            },
        },
    }
