/**
 * src/db.ts
 *
 * MongoDB connection and Mongoose schemas for caching Codeforces data.
 * Caching TTL: 24 hours.  If a document's `fetchedAt` is older than
 * 24 h the caller should refresh from the live API.
 */
import mongoose, { Document } from "mongoose";
export declare function connectDB(): Promise<void>;
export declare const CACHE_TTL_MS: number;
export interface IUserProfileCache extends Document {
    handle: string;
    data: object;
    fetchedAt: Date;
}
export declare const UserProfileCache: mongoose.Model<IUserProfileCache, {}, {}, {}, mongoose.Document<unknown, {}, IUserProfileCache, {}, {}> & IUserProfileCache & Required<{
    _id: mongoose.Types.ObjectId;
}> & {
    __v: number;
}, any>;
export interface IRatingHistoryCache extends Document {
    handle: string;
    data: object[];
    fetchedAt: Date;
}
export declare const RatingHistoryCache: mongoose.Model<IRatingHistoryCache, {}, {}, {}, mongoose.Document<unknown, {}, IRatingHistoryCache, {}, {}> & IRatingHistoryCache & Required<{
    _id: mongoose.Types.ObjectId;
}> & {
    __v: number;
}, any>;
