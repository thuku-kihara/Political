from flask import json, current_app
from datetime import datetime
from sqlalchemy import Column, DateTime
from uuid6 import uuid7

from .extensions import db, db_cache
from .tasks import async_db_write_task

class CacheMixin:
    __indexes__ = []
    __enable_cache__ = True
    # __cache_ttl__ = 3600
    __cacheble_fields__ = []
    __cache_relations__ = []

    @classmethod
    def _get_cache_key(cls, record_id):
        return f"{cls.__tablename__}:{record_id}"

    @classmethod
    def _get_indexed_key(cls, field_name, value):
        normalized_value = str(value).strip().lower() if isinstance(value, str) else str(value)
        return f"index:{cls.__tablename__}:{field_name}:{normalized_value}"

    @classmethod
    def create_async(cls, **kwargs):
        """
        1. Pre-generates a sequential UUIDv7 locally.
        2. Caches the record instantly in Redis (Write-Behind).
        3. Hands the payload to Celery for non-blocking Postgres insertion.
        """
        # 1. Local generation decouples us completely from a Postgres sequence round-trip
        record_id = uuid7()
        record_id_str = str(record_id)
        print("class arguements: ", kwargs)
        print("class name: ", cls.__name__)
        
        # Inject the ID into the record payload
        kwargs['id'] = record_id_str
        
        # 2. Populate Redis immediately so subsequent GET requests do not trigger a cache miss
        if cls.__enable_cache__:
            try:
                print(f"*** Writing {cls.__tablename__} ID {record_id_str} to cache ***")
                cache_write = cls.write_to_cache(**kwargs)
                print(f"*** Cache write result for {cls.__tablename__} ID {record_id_str}: {cache_write} ***") 
            except Exception as e:
                print(f"Error occurred while writing to cache for {cls.__tablename__} ID {record_id_str}: {e}")
                pass

        # 3. Offload the heavy database write transaction safely to Celery
        async_db_write_task.delay(
            action='create', 
            table_name=cls.__tablename__, 
            data=kwargs
        )
        
        return kwargs

    @classmethod
    def update_async(cls, **kwargs):
        """
        1. Instantly updates Redis with the new data, keeping the existing remaining TTL.
        2. Offloads the DB update statement to Celery.
        """
        if cls.__enable_cache__:
            cache_key = cls._get_cache_key(cls.id)
            # pipeline.watch(cache_key)
            try:
                cache = db_cache.hgetall(cache_key)
                print("cache: ", cache)
                if cache:
                    current_data = json.loads(cache)
                    current_data.update(kwargs)
                    print("current data: ", current_data)
                    cls.write_to_cache(**current_data)
                    # db_cache.set(cache_key, json.dumps(current_data, default=str))

            except Exception:
                print(f"Error occurred while updating cache for {cls.__tablename__} ID {cls.id}")
                pass

        # 2. Asynchronous DB offloading
        print(cls.__tablename__, cls.id, kwargs)
        async_db_write_task.delay(
            action='update', 
            table_name=cls.__tablename__, 
            record_id=cls.id.__str__(), 
            data=kwargs
        )
        return kwargs

    @classmethod
    def get_by_field(cls, field_name, value):
        """High performance point-lookup using Redis indexes before falling back to DB."""
        if field_name not in cls.__indexes__ or not cls.__enable_cache__:
            return cls.query.filter(getattr(cls, field_name) == value).first()

        indexed_key = cls._get_indexed_key(field_name, value)
        try:
            cache_record = db_cache.hgetall(indexed_key)
            print(f"*** Cache hit for {cls.__tablename__} on {field_name}={value}: {cache_record} ***")
            if cache_record:
                return cls(**cache_record)
        except Exception as e:
            print(f"Error occurred while looking up cache for {cls.__tablename__} on {field_name}={value}: {e}")
            

        # Cache Miss
        record = cls.query.filter(getattr(cls, field_name) == value).first()
        if record:
            record.write_to_cache(**{item: getattr(record, item) for item in cls.__cacheble_fields__ if hasattr(record, item)})
        return record

    @classmethod
    def get_by_id(cls, record_id):
        """Primary Key ID cache lookup."""
        if not cls.__enable_cache__:
            return cls.query.get(record_id)

        cache_key = cls._get_cache_key(record_id)
        try:
            cached_data = db_cache.hgetall(cache_key)
            if cached_data:
                data_dict = json.loads(cached_data)
                
                # Strip out relation keys so the SQLAlchemy constructor doesn't crash
                base_data = {
                    k: v for k, v in data_dict.items()\
                          if k not in cls.__cache_relations__ and\
                              k in cls.__cacheble_fields__
                }
                instance = cls(**base_data)
                
                # # Attach relations back as lazy dictionary or raw properties if needed
                # for relation in cls.__cache_relations__:
                #     if relation in data_dict:
                #         setattr(instance, f"_cached_{relation}", data_dict[relation])
                        
                return instance
        except Exception:
            pass

        record = cls.query.get(record_id)
        if record:
            # instance = cls(**json.loads(record))
            record.write_to_cache(cls.id, {item: getattr(record, item) for item in cls.__cacheble_fields__ if hasattr(record, item)})
            return record

    @classmethod
    def write_to_cache(cls, **kwargs):
        if not cls.__enable_cache__:
            return

        print(f"*** Writing {cls.__tablename__} ID {cls.id} to cache ***")
        cache_key = cls._get_cache_key(kwargs.get('id') or cls.id)
        print(f"*** Cache key for {cls.__tablename__} ID {cls.id or kwargs.get('id')}: {cache_key} ***")
        cache_data = {**kwargs}
        print(f"*** Cache data for {cls.__tablename__} ID {cls.id}: {cache_data} ***")

        # Handle inline small relations serialization
        # for relation in self.__cache_relations__:
        #     related_data = getattr(self, relation)
        #     if isinstance(related_data, list):
        #         current_data[relation] = [
        #             {c.name: getattr(item, c.name) for c in item.__table__.columns}
        #             for item in related_data
        #         ]

        try:
            db_cache.hset(cache_key, mapping=cache_data)
            index_items = {item: kwargs.get(item) for item in cls.__indexes__ if item in kwargs}
            for index_item, v in index_items.items():
                print(f"*** Writing index for {cls.__tablename__} on {index_item}={v} ***")
                db_cache.hset(cls._get_indexed_key(index_item, v), mapping=cache_data)
            # print(f"*** Cache write response for {cls.__tablename__} ID {cls.id} ***")
            # Map Pointers
            # for field in self.__indexes__:
            #     field_val = getattr(self, field, None)
            #     if field_val is not None:
            #         pipe.set(self._get_indexed_key(field, field_val), record_id)
            return cache_key
        except Exception as e:
            print(f"Error occurred while writing to cache for {cls.__tablename__} ID {cls.id}: {e}")
            pass


class CRUDMixin(object):
    """Mixin that adds convenience methods for CRUD (create, read, update, delete) operations."""

    @classmethod
    def create(cls, **kwargs):
        """Create a new record and save it the database."""
        instance = cls(**kwargs)
        return instance.save()

    def update(self, commit=True, **kwargs):
        """Update specific fields of a record."""
        for attr, value in kwargs.items():
            setattr(self, attr, value)
        return commit and self.save() or self

    def save(self, add=True, commit=True):
        """Save the record."""
        if add:
            try:
                db.session.add(self)
            except Exception as add_exception:
                if current_app.debug:
                    print(add_exception)
                db.session.rollback()
        if commit:
            try:
                db.session.commit()
            except Exception as commit_excemption:
                print(commit_excemption)
        return self

    def save_all(self, commit=True, instances=[]):
        """
        Save multiple records.
        """
        instances_to_save = [instance for instance in instances if isinstance(self, instance)]
        added_instances = db.session.add_all(instances_to_save)
        if commit:
            self.save(add=False)
        return added_instances

    def delete(self, commit=True):
        """Remove the record from the database."""
        db.session.delete(self)
        return commit and self.save


class Model(CRUDMixin, db.Model, CacheMixin):
    """
    """
    __abstract__ = True
    created_at = Column(DateTime, default=datetime.now())
    updated_at = Column(DateTime, default=datetime.now())
