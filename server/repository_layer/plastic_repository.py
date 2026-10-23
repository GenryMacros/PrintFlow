from typing import List, Tuple

from server.db.db_client import DbClient
from server.db.tables.color import Color
from server.db.tables.plastic import Plastic
from server.db.tables.plastic_type import PlasticType
from server.db.tables.vendor import Vendor
from server.models.color import ColorModel
from server.models.palstic import PlasticModel
from server.models.plastic_type import PlasticTypeModel
from server.models.vendor import VendorModel


class PlasticRepository:
    def __init__(self, db_client: DbClient):
        self.db_client = db_client

    async def add_new_plastic(self, new_plastic: PlasticModel) -> PlasticModel:
        color_record, plastic_type_record, vendor_record = await self._get_plastic_data(new_plastic)
        added_plastic = await self.db_client.add_plastic(Plastic(
            -1, color_record.id, plastic_type_record.id,
            vendor_record.id, new_plastic.kg_left
        ))
        new_plastic.id = added_plastic.id
        return new_plastic

    async def remove_plastic(self, plastic_id: int) -> PlasticModel:
        deleted_plastic = await self.db_client.delete_plastic(plastic_id)
        plastic_color = await self.db_client.select_color_by_id(deleted_plastic.color_id)
        plastic_type = await self.db_client.select_plastic_type_by_id(deleted_plastic.plastic_type_id)
        plastic_vendor = await self.db_client.select_vendor_by_id(deleted_plastic.vendor_id)

        return PlasticModel(
            id=deleted_plastic.id,
            color=[plastic_color.r, plastic_color.g, plastic_color.b],
            type=plastic_type.name,
            vendor=plastic_vendor.name,
            kg_left=deleted_plastic.kg_left
        )

    async def update_plastic_amount(self, new_plastic: PlasticModel) -> PlasticModel:
        color_record, plastic_type_record, vendor_record = await self._get_plastic_data(new_plastic)

        added_plastic = await self.db_client.update_plastic(Plastic(
            new_plastic.id, color_record.id, plastic_type_record.id,
            vendor_record.id, new_plastic.kg_left
        ))

        plastic_color = await self.db_client.select_color_by_id(added_plastic.color_id)
        plastic_type = await self.db_client.select_plastic_type_by_id(added_plastic.plastic_type_id)
        plastic_vendor = await self.db_client.select_vendor_by_id(added_plastic.vendor_id)


        return PlasticModel(
            id=added_plastic.id,
            color=[plastic_color.r, plastic_color.g, plastic_color.b],
            type=plastic_type.name,
            vendor=plastic_vendor.name,
            kg_left=added_plastic.kg_left
        )

    async def plastic(self) -> List[PlasticModel]:
        plastics = await self.db_client.select_plastic()
        output: List[PlasticModel] = []
        for pl in plastics:
            plastic_color = await self.db_client.select_color_by_id(pl.color_id)
            plastic_type = await self.db_client.select_plastic_type_by_id(pl.plastic_type_id)
            plastic_vendor = await self.db_client.select_vendor_by_id(pl.vendor_id)

            new_plastic_model = PlasticModel(id=pl.id,
                                             color=[plastic_color.r, plastic_color.g, plastic_color.b],
                                             vendor=plastic_vendor.name,
                                             type=plastic_type.name,
                                             kg_left=pl.kg_left)
            output.append(new_plastic_model)
        output = sorted(output, key=lambda x: x.id)
        return output

    async def vendors(self) -> List[VendorModel]:
        db_vendors = await self.db_client.select_vendors()
        output: List[VendorModel] = []
        for vendor in db_vendors:
            output.append(VendorModel(
                name=vendor.name
            ))
        return output

    async def plastic_types(self) -> List[PlasticTypeModel]:
        db_result = await self.db_client.select_plastic_types()
        output: List[PlasticTypeModel] = []

        for plastic_type in db_result:
            output.append(PlasticTypeModel(name=plastic_type.name))
        return output

    async def plastic_colors(self) -> List[ColorModel]:
        db_result = await self.db_client.select_colors()

        output: List[ColorModel] = []
        for color in db_result:
            output.append(ColorModel(value=[color.r, color.g, color.b]))
        return output

    async def _get_plastic_data(self, new_plastic: PlasticModel) -> Tuple[Color, PlasticType, Vendor]:
        color = new_plastic.color
        if type(color) == str:
            color = tuple(int(color.lstrip('#')[i:i + 2], 16) for i in (0, 2, 4))

        color_record = await self.db_client.select_color_by_rgb(color[0], color[1], color[2])
        if not color_record:
            color_record = await self.db_client.add_color(Color(-1, color[0], color[1], color[2]))

        plastic_type_record = await self.db_client.select_plastic_type_by_name(new_plastic.type)
        if not plastic_type_record:
            raise NotImplementedError("Provided plastic not found in db")

        vendor_record = await self.db_client.select_vendor_by_name(new_plastic.vendor)
        if not vendor_record:
            raise NotImplementedError("Provided vendor not found in db")

        return color_record, plastic_type_record, vendor_record
